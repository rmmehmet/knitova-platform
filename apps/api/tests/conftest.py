import os
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url

from knitova_api.config import Settings

_development = Settings()
for _name, _url in (
    ("KNITOVA_DATABASE_URL", _development.database_url),
    ("KNITOVA_MIGRATION_DATABASE_URL", _development.migration_database_url),
):
    # Tests empty the tables, so they never use the development database itself.
    _test_url = make_url(_url.get_secret_value()).set(database="knitova_test")
    os.environ[_name] = _test_url.render_as_string(hide_password=False)

from knitova_api.main import app
from knitova_api.migrate import upgrade

PASSWORD = "a long test password"


@pytest.fixture(scope="session")
def owner_engine() -> Iterator[Engine]:
    upgrade()
    engine = create_engine(os.environ["KNITOVA_MIGRATION_DATABASE_URL"])
    yield engine
    engine.dispose()


@pytest.fixture
def database(owner_engine: Engine) -> Engine:
    with owner_engine.begin() as connection:
        connection.execute(text("TRUNCATE users, companies, attempts CASCADE"))
    return owner_engine


class Mailbox:
    """Reads the messages that the API writes to a folder."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def messages(self, address: str) -> list[str]:
        texts = [path.read_text("utf-8") for path in sorted(self._folder.glob("*.txt"))]
        return [message for message in texts if f"To: {address}\n" in message]

    def token(self, address: str) -> str:
        found = re.search(r"#token=(\S+)", self.messages(address)[-1])
        assert found
        return found.group(1)


@pytest.fixture
def mailbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Mailbox:
    monkeypatch.setattr("knitova_api.accounts.mail.FOLDER", tmp_path)
    return Mailbox(tmp_path)


@pytest.fixture
def files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("knitova_api.storage.FOLDER", tmp_path / "files")


@pytest.fixture
def visitor(database: Engine, mailbox: Mailbox, files: None) -> Callable[[], TestClient]:
    """Each call is another browser."""
    return lambda: TestClient(app, base_url="http://localhost")


type Person = Callable[[str], TestClient]


@pytest.fixture
def person(visitor: Callable[[], TestClient], mailbox: Mailbox) -> Person:
    """A browser in which the named person has an account and is logged in."""

    def log_in(name: str) -> TestClient:
        browser = visitor()
        email = f"{name}@example.com"
        answer = browser.post(
            "/api/v1/auth/register",
            json={"name": name.title(), "email": email, "password": PASSWORD, "language": "en"},
        )
        assert answer.status_code == 202
        browser.post("/api/v1/auth/confirm", json={"token": mailbox.token(email)})
        answer = browser.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
        assert answer.status_code == 204
        return browser

    return log_in


def found(browser: TestClient, name: str) -> dict[str, Any]:
    answer = browser.post("/api/v1/companies", json={"name": name, "country": "Türkiye"})
    assert answer.status_code == 201
    company: dict[str, Any] = answer.json()
    return company


def my_id(browser: TestClient) -> str:
    return str(browser.get("/api/v1/me").json()["id"])


def add(database: Engine, company: dict[str, Any], browser: TestClient, role: str) -> str:
    """Add a member without an invitation."""
    user = my_id(browser)
    with database.begin() as connection:
        connection.execute(
            text("SELECT set_config('app.company_id', :company, true)"), {"company": company["id"]}
        )
        connection.execute(
            text("INSERT INTO memberships (company_id, user_id, role) VALUES (:c, :u, :r)"),
            {"c": company["id"], "u": user, "r": role},
        )
    return user
