from collections.abc import Callable
from typing import Any

import pytest
from conftest import PASSWORD, Mailbox, Person
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text
from sqlalchemy.engine import Engine

type Visitor = Callable[[], TestClient]

ANNA = "anna@example.com"


def register(browser: TestClient, **changes: str) -> Response:
    body = {"name": "Anna", "email": ANNA, "password": PASSWORD, "language": "en"} | changes
    answer: Response = browser.post("/api/v1/auth/register", json=body)
    return answer


def log_in(browser: TestClient, email: str = ANNA, password: str = PASSWORD) -> Response:
    body = {"email": email, "password": password}
    answer: Response = browser.post("/api/v1/auth/login", json=body)
    return answer


def outcome(answer: Response) -> tuple[int, Any]:
    return answer.status_code, answer.json() if answer.content else None


def test_register_confirm_and_log_in(visitor: Visitor, mailbox: Mailbox) -> None:
    browser = visitor()
    assert register(browser).status_code == 202
    assert outcome(log_in(browser)) == (403, {"code": "email_unconfirmed"})

    answer = browser.post("/api/v1/auth/confirm", json={"token": mailbox.token(ANNA)})
    assert answer.status_code == 204
    assert log_in(browser).status_code == 204
    me = browser.get("/api/v1/me").json()
    assert (me["name"], me["email"]) == ("Anna", ANNA)


def test_session_cookie_is_hidden_from_scripts(person: Person) -> None:
    browser = person("anna")
    cookie = log_in(browser).headers["set-cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie


def test_log_out_ends_the_session_on_the_server(person: Person, visitor: Visitor) -> None:
    browser = person("anna")
    copied = visitor()
    copied.cookies.update(browser.cookies)
    assert copied.get("/api/v1/me").status_code == 200

    assert browser.post("/api/v1/auth/logout").status_code == 204
    assert outcome(copied.get("/api/v1/me")) == (401, {"code": "signed_out"})


def test_address_is_the_same_in_capital_letters(person: Person) -> None:
    assert log_in(person("anna"), email=" ANNA@Example.com").status_code == 204


def test_wrong_password_and_unknown_address_answer_the_same(person: Person) -> None:
    browser = person("anna")
    wrong = outcome(log_in(browser, password="not the password"))
    assert wrong == (401, {"code": "wrong_login"})
    assert outcome(log_in(browser, email="nobody@example.com")) == wrong


def test_registering_a_used_address_reveals_and_changes_nothing(
    person: Person, visitor: Visitor, mailbox: Mailbox
) -> None:
    person("anna")
    browser = visitor()
    new = outcome(register(browser, email="new@example.com"))
    assert outcome(register(browser, name="Eve", password="another long password")) == new
    assert "already" in mailbox.messages(ANNA)[-1]
    assert log_in(browser, password="another long password").status_code == 401
    assert log_in(browser).status_code == 204


def test_registering_again_before_confirming_replaces_the_first_try(
    visitor: Visitor, mailbox: Mailbox
) -> None:
    browser = visitor()
    register(browser, password="the first long password")
    first = mailbox.token(ANNA)
    register(browser)
    assert browser.post("/api/v1/auth/confirm", json={"token": first}).status_code == 400
    browser.post("/api/v1/auth/confirm", json={"token": mailbox.token(ANNA)})
    assert log_in(browser, password="the first long password").status_code == 401
    assert log_in(browser).status_code == 204


def test_new_password_ends_every_session(
    person: Person, visitor: Visitor, mailbox: Mailbox
) -> None:
    old = person("anna")
    browser = visitor()
    answer = browser.post("/api/v1/auth/forgot", json={"email": ANNA, "language": "tr"})
    unknown = browser.post("/api/v1/auth/forgot", json={"email": "x@example.com", "language": "tr"})
    assert outcome(answer) == outcome(unknown)
    assert mailbox.messages("x@example.com") == []

    new = {"token": mailbox.token(ANNA), "password": "my new long password"}
    assert browser.post("/api/v1/auth/reset", json=new).status_code == 204
    assert old.get("/api/v1/me").status_code == 401
    assert log_in(browser).status_code == 401
    assert log_in(browser, password="my new long password").status_code == 204
    assert outcome(browser.post("/api/v1/auth/reset", json=new)) == (400, {"code": "link_invalid"})


def test_a_link_works_only_for_its_purpose_and_time(
    visitor: Visitor, mailbox: Mailbox, database: Engine
) -> None:
    browser = visitor()
    register(browser)
    token = mailbox.token(ANNA)
    reset = {"token": token, "password": "my new long password"}
    assert browser.post("/api/v1/auth/reset", json=reset).status_code == 400
    with database.begin() as connection:
        connection.execute(text("UPDATE email_tokens SET expires_at = now()"))
    assert browser.post("/api/v1/auth/confirm", json={"token": token}).status_code == 400


def test_expired_session(person: Person, database: Engine) -> None:
    browser = person("anna")
    with database.begin() as connection:
        connection.execute(text("UPDATE sessions SET expires_at = now()"))
    assert browser.get("/api/v1/me").status_code == 401


def test_repeated_wrong_passwords_are_slowed_down(person: Person) -> None:
    browser = person("anna")
    answers = [log_in(browser, password="wrong").status_code for _ in range(11)]
    assert answers[-1] == 429
    assert outcome(log_in(browser)) == (429, {"code": "too_many_attempts"})
    assert log_in(browser, email="someone@example.com").status_code == 401


def test_repeated_mail_requests_are_slowed_down(visitor: Visitor, mailbox: Mailbox) -> None:
    browser = visitor()
    codes = [register(browser).status_code for _ in range(7)]
    assert codes[-1] == 429
    assert len(mailbox.messages(ANNA)) == codes.count(202)


def test_secrets_are_not_stored(person: Person, database: Engine, mailbox: Mailbox) -> None:
    browser = person("anna")
    with database.connect() as connection:
        rows = [
            str(row)
            for table in ("users", "sessions", "email_tokens", "attempts")
            for row in connection.execute(text(f"SELECT * FROM {table}"))
        ]
    stored = " ".join(rows)
    assert "$argon2id$" in stored
    for secret in (PASSWORD, browser.cookies["knitova_session"], mailbox.token(ANNA)):
        assert secret not in stored


@pytest.mark.parametrize(
    "change", [{"password": "short"}, {"email": "no-address"}, {"name": "  "}, {"name": "a\nb"}]
)
def test_unusable_registration(visitor: Visitor, change: dict[str, str]) -> None:
    answer = register(visitor(), **change)
    assert outcome(answer) == (422, {"code": "invalid", "fields": list(change)})


def test_requests_from_another_site_are_refused(person: Person) -> None:
    browser = person("anna")
    answer = browser.post("/api/v1/auth/logout", headers={"Origin": "https://evil.example"})
    assert outcome(answer) == (403, {"code": "other_site"})
    assert browser.get("/api/v1/me").status_code == 200


def test_change_own_name(person: Person) -> None:
    browser = person("anna")
    assert browser.patch("/api/v1/me", json={"name": "Anna B."}).status_code == 200
    assert browser.get("/api/v1/me").json()["name"] == "Anna B."
