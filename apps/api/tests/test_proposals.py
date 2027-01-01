import logging
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from conftest import Person, add, found
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import ProgrammingError

from ai_engine.provider import (
    Answer,
    InvalidReadingError,
    ProviderName,
    ProviderRefusedError,
    ProviderUnavailableError,
    RawReading,
)
from knitova_api.config import settings
from knitova_api.database import transaction
from knitova_api.designs.proposals import language_provider
from knitova_api.main import app

SECRET = "gizli bere, çift kat, boy 30 cm"


class FakeProvider:
    """Answers with a prepared reading. It is not a language model."""

    name: ProviderName = "local"

    def __init__(self) -> None:
        self.calls = 0
        self.error: Exception | None = None

    def read(self, description: str) -> Answer:
        self.calls += 1
        if self.error:
            raise self.error
        reading = RawReading.model_validate(
            {
                "layers": {"value": 2, "quote": "çift kat"},
                "height": {"millimetres": 300, "measured_on": "finished", "quote": "boy 30 cm"},
            }
        )
        return Answer(reading=reading, model="fake", input_tokens=12, output_tokens=34)


@pytest.fixture
def provider() -> Iterator[FakeProvider]:
    fake = FakeProvider()
    app.dependency_overrides[language_provider] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


def ask(browser: TestClient, company: dict[str, Any], description: str = SECRET) -> Any:
    return browser.post(
        f"/api/v1/companies/{company['id']}/proposals",
        json={"description": description, "layers": 1},
    )


def saved(database: Engine, company: dict[str, Any]) -> list[dict[str, Any]]:
    with database.begin() as connection:
        connection.execute(
            text("SELECT set_config('app.company_id', :company, true)"), {"company": company["id"]}
        )
        rows = connection.execute(text("SELECT * FROM ai_requests ORDER BY id"))
        return [dict(row) for row in rows.mappings()]


def test_a_description_becomes_a_proposal(
    person: Person, provider: FakeProvider, database: Engine
) -> None:
    anna = person("anna")
    company = found(anna, "A")
    answer = ask(anna, company)
    assert answer.status_code == 200
    body = answer.json()
    assert body["layers"] == {"quote": "çift kat", "value": 2}
    assert body["height_mm"]["value"] == 600
    assert "gauge" in body["missing"]
    [row] = saved(database, company)
    assert (row["model"], row["input_tokens"], row["output_tokens"]) == ("fake", 12, 34)
    assert (row["result"], row["prompt_version"]) == ("answered", "1")


def test_the_description_is_neither_stored_nor_logged(
    person: Person,
    provider: FakeProvider,
    database: Engine,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    anna = person("anna")
    company = found(anna, "A")
    ask(anna, company)
    provider.error = ProviderUnavailableError("APITimeoutError")
    ask(anna, company)
    assert "gizli" not in str(saved(database, company))
    assert "gizli" not in caplog.text


def test_only_people_who_edit_designs_may_ask(
    person: Person, provider: FakeProvider, database: Engine, visitor: Callable[[], TestClient]
) -> None:
    anna = person("anna")
    company = found(anna, "A")
    for role, status in (
        ("admin", 200),
        ("designer", 200),
        ("technician", 403),
        ("viewer", 403),
    ):
        member = person(role)
        add(database, company, member, role)
        assert ask(member, company).status_code == status, role
    assert ask(person("outsider"), company).status_code == 404
    assert ask(visitor(), company).status_code == 401
    assert provider.calls == 2


def test_the_daily_limit_counts_for_each_company(
    person: Person, provider: FakeProvider, monkeypatch: pytest.MonkeyPatch, database: Engine
) -> None:
    monkeypatch.setattr(settings(), "ai_daily_limit", 2)
    anna = person("anna")
    company = found(anna, "A")
    provider.error = ProviderUnavailableError("offline")
    assert ask(anna, company).status_code == 502  # A failed request may have cost money too.
    provider.error = None
    assert ask(anna, company).status_code == 200
    answer = ask(anna, company)
    assert (answer.status_code, answer.json()) == (429, {"code": "ai_limit_reached"})
    assert provider.calls == 2

    assert ask(anna, found(anna, "B")).status_code == 200
    with database.begin() as connection:
        connection.execute(
            text("SELECT set_config('app.company_id', :company, true)"), {"company": company["id"]}
        )
        connection.execute(text("UPDATE ai_requests SET at = at - interval '25 hours'"))
    assert ask(anna, company).status_code == 200


@pytest.mark.parametrize(
    ("error", "code", "result"),
    [
        (ProviderUnavailableError("x"), "ai_unavailable", "unavailable"),
        (ProviderRefusedError("x"), "ai_invalid_reading", "refused"),
        (InvalidReadingError("x"), "ai_invalid_reading", "invalid"),
    ],
)
def test_a_provider_without_a_usable_answer(
    person: Person,
    provider: FakeProvider,
    database: Engine,
    error: Exception,
    code: str,
    result: str,
) -> None:
    anna = person("anna")
    company = found(anna, "A")
    provider.error = error
    answer = ask(anna, company)
    assert (answer.status_code, answer.json()) == (502, {"code": code})
    assert saved(database, company)[0]["result"] == result


def test_without_a_key_nothing_is_sent(
    person: Person, database: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A key that other programs on this computer use must not count.
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-ours")
    monkeypatch.setattr(settings(), "anthropic_api_key", None)
    monkeypatch.setattr(settings(), "local_model", None)
    anna = person("anna")
    company = found(anna, "A")
    path = f"/api/v1/companies/{company['id']}/proposals"
    assert anna.get(path).json() == {"provider": None}
    answer = ask(anna, company)
    assert (answer.status_code, answer.json()) == (503, {"code": "ai_not_configured"})
    assert saved(database, company) == []
    assert person("outsider").get(path).status_code == 404


def test_people_see_where_the_description_goes(
    person: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    anna = person("anna")
    path = f"/api/v1/companies/{found(anna, 'A')['id']}/proposals"
    monkeypatch.setattr(settings(), "local_model", None)
    monkeypatch.setattr(settings(), "anthropic_api_key", SecretStr("test-key"))
    assert anna.get(path).json() == {"provider": "claude"}
    # With both, the one that keeps the description here is used.
    monkeypatch.setattr(settings(), "local_model", "test-model")
    assert anna.get(path).json() == {"provider": "local"}


def test_the_description_has_a_length(person: Person, provider: FakeProvider) -> None:
    anna = person("anna")
    company = found(anna, "A")
    for description in ("", "   ", "a" * 2001):
        assert ask(anna, company, description).status_code == 422
    assert provider.calls == 0


def test_requests_belong_to_one_company(
    person: Person, provider: FakeProvider, database: Engine
) -> None:
    anna, berk = person("anna"), person("berk")
    company, other = found(anna, "A"), found(berk, "B")
    ask(anna, company)
    with transaction(company_id=other["id"]) as connection:
        assert connection.execute(text("SELECT count(*) FROM ai_requests")).scalar_one() == 0
    for change in ("DELETE FROM ai_requests", "UPDATE ai_requests SET at = now()"):
        with (
            pytest.raises(ProgrammingError, match="permission denied"),
            transaction(company_id=company["id"]) as connection,
        ):
            connection.execute(text(change))
