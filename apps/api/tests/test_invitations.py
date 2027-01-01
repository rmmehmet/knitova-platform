from typing import Any

import pytest
from conftest import Person, add, found
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import Engine

from knitova_api.companies.permissions import ALLOWED, Permission, Role
from knitova_api.database import transaction


def invite(browser: TestClient, company: dict[str, Any], email: str, role: str = "designer") -> Any:
    path = f"/api/v1/companies/{company['id']}/invitations"
    return browser.post(path, json={"email": email, "role": role})


def accept(browser: TestClient, token: str) -> tuple[int, Any]:
    answer = browser.post("/api/v1/invitations/accept", json={"token": token})
    return answer.status_code, answer.json()


INVALID = (400, {"code": "link_invalid"})


def test_invited_person_joins_once(person: Person) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    answer = invite(anna, company, " BERK@example.com")
    assert answer.status_code == 201
    token = answer.json()["token"]
    path = f"/api/v1/companies/{company['id']}"
    (listed,) = anna.get(f"{path}/invitations").json()
    assert (listed["email"], listed["role"]) == ("berk@example.com", "designer")
    assert "token" not in listed

    status, joined = accept(berk, token)
    assert (status, joined["slug"], joined["role"]) == (200, company["slug"], "designer")
    assert len(berk.get(f"{path}/members").json()) == 2
    assert anna.get(f"{path}/invitations").json() == []
    assert accept(berk, token) == INVALID


def test_link_is_only_for_the_invited_address(person: Person) -> None:
    anna, berk, eve = person("anna"), person("berk"), person("eve")
    token = invite(anna, found(anna, "A"), "berk@example.com").json()["token"]
    assert accept(eve, token) == (403, {"code": "other_address"})
    assert eve.get("/api/v1/companies").json() == []
    assert accept(berk, token)[0] == 200


def test_expired_cancelled_and_replaced_links(person: Person, database: Engine) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    first = invite(anna, company, "berk@example.com").json()
    second = invite(anna, company, "berk@example.com").json()
    assert accept(berk, first["token"]) == INVALID

    path = f"/api/v1/companies/{company['id']}/invitations"
    assert anna.delete(f"{path}/{second['id']}").status_code == 204
    assert anna.delete(f"{path}/{second['id']}").status_code == 404
    assert accept(berk, second["token"]) == INVALID

    third = invite(anna, company, "berk@example.com").json()
    with database.begin() as connection:
        connection.execute(
            text("SELECT set_config('app.company_id', :id, true)"), {"id": company["id"]}
        )
        changed = connection.execute(text("UPDATE invitations SET expires_at = now()"))
        assert changed.rowcount == 1
    assert accept(berk, third["token"]) == INVALID
    assert anna.get(path).json() == []


def test_admin_cannot_handle_owner_invitations(person: Person, database: Engine) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    add(database, company, berk, "admin")
    assert invite(berk, company, "new@example.com", "owner").status_code == 403
    owner = invite(anna, company, "new@example.com", "owner").json()
    assert invite(berk, company, "new@example.com", "viewer").status_code == 403
    path = f"/api/v1/companies/{company['id']}/invitations"
    assert berk.delete(f"{path}/{owner['id']}").status_code == 403
    assert [item["id"] for item in anna.get(path).json()] == [owner["id"]]


def test_member_cannot_be_invited_again(person: Person) -> None:
    anna = person("anna")
    answer = invite(anna, found(anna, "A"), "anna@example.com", "viewer")
    assert (answer.status_code, answer.json()) == (409, {"code": "already_member"})


@pytest.mark.parametrize("role", list(Role))
def test_who_may_invite(person: Person, database: Engine, role: Role) -> None:
    owner, member = person("owner"), person("member")
    company = found(owner, "A")
    add(database, company, member, role)
    waiting = invite(owner, company, "one@example.com").json()["id"]
    may = role in ALLOWED[Permission.MANAGE_MEMBERS]
    path = f"/api/v1/companies/{company['id']}/invitations"
    assert member.get(path).status_code == (200 if may else 403)
    answer = invite(member, company, "two@example.com", "viewer")
    assert answer.status_code == (201 if may else 403)
    assert member.delete(f"{path}/{waiting}").status_code == (204 if may else 403)


def test_other_companies_and_signed_out_people(person: Person, visitor: Any) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    found(berk, "B")
    waiting = invite(anna, company, "new@example.com").json()
    path = f"/api/v1/companies/{company['id']}/invitations"
    for browser, expected in ((berk, 404), (visitor(), 401)):
        assert browser.get(path).status_code == expected
        assert invite(browser, company, "x@example.com").status_code == expected
        assert browser.delete(f"{path}/{waiting['id']}").status_code == expected
    assert accept(visitor(), waiting["token"])[0] == 401


def test_secret_is_not_stored_and_rows_are_separated(person: Person, database: Engine) -> None:
    anna = person("anna")
    company = found(anna, "A")
    token = invite(anna, company, "new@example.com").json()["token"]
    with transaction() as connection:
        assert connection.execute(text("SELECT * FROM invitations")).all() == []
    with transaction(company_id=company["id"]) as connection:
        (row,) = connection.execute(text("SELECT * FROM invitations")).all()
    assert token not in str(row)
