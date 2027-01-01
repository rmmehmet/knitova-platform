from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import pytest
from conftest import Person
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import Engine

from knitova_api.companies.permissions import ALLOWED, Permission, Role
from knitova_api.database import transaction


def found(browser: TestClient, name: str) -> dict[str, Any]:
    answer = browser.post("/api/v1/companies", json={"name": name, "country": "Türkiye"})
    assert answer.status_code == 201
    company: dict[str, Any] = answer.json()
    return company


def my_id(browser: TestClient) -> str:
    return str(browser.get("/api/v1/me").json()["id"])


def add(database: Engine, company: dict[str, Any], browser: TestClient, role: str) -> str:
    """Add a member directly, because invitations do not exist yet."""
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


def test_create_and_list(person: Person) -> None:
    anna = person("anna")
    company = found(anna, "Işık Örme")
    assert (company["slug"], company["role"]) == ("isik-orme", "owner")
    assert found(anna, "Işık örme")["slug"] != "isik-orme"
    assert [item["name"] for item in anna.get("/api/v1/companies").json()] == [
        "Işık Örme",
        "Işık örme",
    ]
    assert person("berk").get("/api/v1/companies").json() == []


def test_everything_needs_a_login(visitor: Any) -> None:
    company = f"/api/v1/companies/{uuid4()}"
    for method, path in [
        ("GET", "/api/v1/me"),
        ("GET", "/api/v1/companies"),
        ("POST", "/api/v1/companies"),
        ("PATCH", company),
        ("GET", f"{company}/members"),
        ("PATCH", f"{company}/members/{uuid4()}"),
        ("DELETE", f"{company}/members/{uuid4()}"),
    ]:
        assert visitor().request(method, path, json={}).status_code == 401, path


def test_another_company_looks_like_it_does_not_exist(person: Person) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    found(berk, "B")
    for company_id in (company["id"], str(uuid4())):
        path = f"/api/v1/companies/{company_id}"
        member = f"{path}/members/{my_id(anna)}"
        answers = [
            berk.patch(path, json={"name": "Taken", "country": "X"}),
            berk.get(f"{path}/members"),
            berk.patch(member, json={"role": "viewer"}),
            berk.delete(member),
        ]
        assert [(answer.status_code, answer.json()) for answer in answers] == [
            (404, {"code": "not_found"})
        ] * 4
    assert anna.get("/api/v1/companies").json()[0]["name"] == "A"


def test_a_member_of_another_company_cannot_be_changed(person: Person) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    found(berk, "B")
    path = f"/api/v1/companies/{company['id']}/members/{my_id(berk)}"
    assert anna.patch(path, json={"role": "viewer"}).status_code == 404
    assert anna.delete(path).status_code == 404
    assert berk.get("/api/v1/companies").json()[0]["role"] == "owner"


@pytest.mark.parametrize("role", list(Role))
def test_what_each_role_may_do(person: Person, database: Engine, role: Role) -> None:
    owner, member, other = person("owner"), person("member"), person("other")
    company = found(owner, "A")
    add(database, company, member, role)
    other_id = add(database, company, other, "viewer")
    path = f"/api/v1/companies/{company['id']}"

    assert member.get(f"{path}/members").status_code == 200
    may_change = role in ALLOWED[Permission.MANAGE_COMPANY]
    answer = member.patch(path, json={"name": "New", "country": "Italy"})
    assert answer.status_code == (200 if may_change else 403)
    may_manage = role in ALLOWED[Permission.MANAGE_MEMBERS]
    answer = member.patch(f"{path}/members/{other_id}", json={"role": "designer"})
    assert answer.status_code == (204 if may_manage else 403)
    answer = member.delete(f"{path}/members/{other_id}")
    assert answer.status_code == (204 if may_manage else 403)


def test_removed_member_loses_access_at_once(person: Person, database: Engine) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    berk_id = add(database, company, berk, "admin")
    path = f"/api/v1/companies/{company['id']}/members"
    assert berk.get(path).status_code == 200
    assert anna.delete(f"{path}/{berk_id}").status_code == 204
    assert berk.get(path).status_code == 404


def test_admin_cannot_touch_or_create_owners(person: Person, database: Engine) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    berk_id = add(database, company, berk, "admin")
    path = f"/api/v1/companies/{company['id']}/members"
    assert berk.patch(f"{path}/{berk_id}", json={"role": "owner"}).status_code == 403
    assert berk.patch(f"{path}/{my_id(anna)}", json={"role": "viewer"}).status_code == 403
    assert berk.delete(f"{path}/{my_id(anna)}").status_code == 403
    assert anna.patch(f"{path}/{berk_id}", json={"role": "owner"}).status_code == 204


def test_last_owner_stays(person: Person) -> None:
    anna = person("anna")
    company = found(anna, "A")
    path = f"/api/v1/companies/{company['id']}/members/{my_id(anna)}"
    for answer in (anna.patch(path, json={"role": "admin"}), anna.delete(path)):
        assert (answer.status_code, answer.json()) == (409, {"code": "last_owner"})


def test_two_owners_cannot_remove_each_other_at_once(person: Person, database: Engine) -> None:
    anna, berk = person("anna"), person("berk")
    for _ in range(5):
        company = found(anna, "A")
        berk_id = add(database, company, berk, "owner")
        path = f"/api/v1/companies/{company['id']}/members"
        with ThreadPoolExecutor(2) as pool:
            first = pool.submit(anna.delete, f"{path}/{berk_id}")
            second = pool.submit(berk.delete, f"{path}/{my_id(anna)}")
        codes = sorted([first.result().status_code, second.result().status_code])
        assert codes == [204, 404]


def test_the_database_itself_separates_companies(person: Person) -> None:
    """The second barrier: queries without a WHERE still see only the allowed rows."""
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    found(berk, "B")

    with transaction() as connection:
        assert connection.execute(text("SELECT * FROM memberships")).all() == []
        assert connection.execute(text("SELECT * FROM companies")).all() == []
    with transaction(user_id=my_id(anna)) as connection:
        names = connection.execute(text("SELECT name FROM companies")).scalars().all()
        assert names == ["A"]
        changed = connection.execute(text("UPDATE memberships SET role = 'viewer'"))
        assert changed.rowcount == 0
    with transaction(company_id=company["id"]) as connection:
        assert len(connection.execute(text("SELECT * FROM memberships")).all()) == 1
    with transaction() as connection:
        # The context ends with its transaction, also on a reused connection.
        assert connection.execute(text("SELECT * FROM memberships")).all() == []


def test_the_application_user_has_no_special_rights(database: Engine) -> None:
    with transaction() as connection:
        row = connection.execute(
            text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        ).one()
        owned = connection.execute(
            text("SELECT count(*) FROM pg_tables WHERE tableowner = current_user")
        ).scalar_one()
    assert (*row, owned) == (False, False, 0)
