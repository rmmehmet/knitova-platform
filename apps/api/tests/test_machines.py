from typing import Any

import pytest
from conftest import Person, add, found
from sqlalchemy import text
from sqlalchemy.engine import Engine
from test_activity import kinds
from test_designs import Workspace

from knitova_api.companies.permissions import ALLOWED, Permission, Role
from knitova_api.database import transaction

MACHINE: dict[str, Any] = {
    "name": "Hall 1",
    "manufacturer": "SHIMA SEIKI",
    "model": "",
    "gauge": "",
    "needles": None,
    "yarn_carriers": None,
}


def test_add_change_and_remove(person: Person) -> None:
    anna = person("anna")
    company = found(anna, "A")
    work = Workspace(anna, company)
    answer = work.call("POST", "/machines", MACHINE)
    assert answer.status_code == 201
    machine = answer.json()
    assert machine == MACHINE | {"id": machine["id"]}

    changed = machine | {"name": "Hall 2", "gauge": "as on the plate", "needles": 1000}
    path = f"/machines/{machine['id']}"
    assert work.call("PATCH", path, changed).json() == changed
    assert work.call("GET", "/machines").json() == [changed]
    assert work.call("DELETE", path).status_code == 204
    assert work.call("DELETE", path).status_code == 404
    assert work.call("PATCH", path, changed).status_code == 404
    assert work.call("GET", "/machines").json() == []
    assert kinds(anna, company)[1:] == ["machine_added", "machine_updated", "machine_removed"]


@pytest.mark.parametrize(
    "change",
    [
        {"name": " "},
        {"gauge": "x" * 121},
        {"model": "a\nb"},
        {"needles": 0},
        {"yarn_carriers": 5001},
    ],
)
def test_unusable_details(person: Person, change: dict[str, Any]) -> None:
    anna = person("anna")
    answer = Workspace(anna, found(anna, "A")).call("POST", "/machines", MACHINE | change)
    assert (answer.status_code, answer.json()["fields"]) == (422, list(change))


@pytest.mark.parametrize("role", list(Role))
def test_what_each_role_may_do(person: Person, database: Engine, role: Role) -> None:
    owner, member = person("owner"), person("member")
    company = found(owner, "A")
    add(database, company, member, role)
    machine = Workspace(owner, company).call("POST", "/machines", MACHINE).json()
    work = Workspace(member, company)
    may = role in ALLOWED[Permission.MANAGE_MACHINES]
    path = f"/machines/{machine['id']}"
    assert work.call("GET", "/machines").status_code == 200
    assert work.call("POST", "/machines", MACHINE).status_code == (201 if may else 403)
    assert work.call("PATCH", path, MACHINE).status_code == (200 if may else 403)
    assert work.call("DELETE", path).status_code == (204 if may else 403)


def test_other_companies_and_signed_out_people(person: Person, visitor: Any) -> None:
    anna, berk = person("anna"), person("berk")
    company, other = found(anna, "A"), found(berk, "B")
    machine = Workspace(anna, company).call("POST", "/machines", MACHINE).json()
    path = f"/machines/{machine['id']}"
    calls: list[tuple[str, str, Any]] = [
        ("GET", "/machines", None),
        ("POST", "/machines", MACHINE),
        ("PATCH", path, MACHINE),
        ("DELETE", path, None),
    ]
    for method, address, body in calls:
        assert Workspace(visitor(), company).call(method, address, body).status_code == 401
        assert Workspace(berk, company).call(method, address, body).status_code == 404
    for method in ("PATCH", "DELETE"):
        assert Workspace(berk, other).call(method, path, MACHINE).status_code == 404
    with transaction(company_id=other["id"]) as connection:
        assert connection.execute(text("SELECT * FROM machines")).all() == []
    assert Workspace(anna, company).call("GET", "/machines").json() == [machine]
