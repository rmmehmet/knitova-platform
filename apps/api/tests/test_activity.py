from typing import Any

import pytest
from conftest import Person, add, found, my_id
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import ProgrammingError
from test_designs import Workspace
from test_invitations import accept, invite

from knitova_api.companies import activity
from knitova_api.companies.permissions import Role
from knitova_api.database import transaction

ABOUT_PEOPLE = {
    "member_invited",
    "invitation_cancelled",
    "member_joined",
    "role_changed",
    "member_removed",
}


def entries(browser: TestClient, company: dict[str, Any]) -> list[dict[str, Any]]:
    answer = browser.get(f"/api/v1/companies/{company['id']}/activity")
    assert answer.status_code == 200
    page: list[dict[str, Any]] = answer.json()["entries"]
    return page


def kinds(browser: TestClient, company: dict[str, Any]) -> list[str]:
    """Oldest first."""
    return [entry["kind"] for entry in reversed(entries(browser, company))]


def test_design_work_is_recorded(person: Person) -> None:
    anna = person("anna")
    company = found(anna, "A")
    work = Workspace(anna, company)
    project = work.project("Winter")
    work.call("PATCH", f"/projects/{project}", {"name": "Spring"})
    design = work.design(project)
    work.save(design, 1, "Second")
    for status in ("in_review", "draft", "in_review", "approved"):
        assert work.set_status(design, status, 2).status_code == 200
    work.call("DELETE", f"/designs/{design['id']}")
    work.call("DELETE", f"/projects/{project}")
    anna.patch(work.path, json={"name": "B", "country": "Türkiye"})

    title = design["latest"]["settings"]["title"]
    found_entries = [(item["kind"], item["target"]) for item in reversed(entries(anna, company))]
    assert found_entries == [
        ("company_created", "A"),
        ("project_created", "Winter"),
        ("project_updated", "Spring"),
        ("design_created", title),
        ("design_saved", "Second"),
        ("design_sent", "Second"),
        ("design_returned", "Second"),
        ("design_sent", "Second"),
        ("design_approved", "Second"),
        ("design_deleted", "Second"),
        ("project_deleted", "Spring"),
        ("company_updated", "B"),
    ]
    assert {item["actor"] for item in entries(anna, company)} == {"Anna"}


def test_changes_to_people_are_recorded(person: Person) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    path = f"/api/v1/companies/{company['id']}"
    waiting = invite(anna, company, "other@example.com").json()
    anna.delete(f"{path}/invitations/{waiting['id']}")
    token = invite(anna, company, "berk@example.com").json()["token"]
    accept(berk, token)
    member = f"{path}/members/{my_id(berk)}"
    for _ in range(2):  # The second time changes nothing.
        assert anna.patch(member, json={"role": "viewer"}).status_code == 204
    anna.delete(member)

    written = entries(anna, company)
    assert [
        (item["kind"], item["actor"], item["target"], item["role"]) for item in reversed(written)
    ] == [
        ("company_created", "Anna", "A", None),
        ("member_invited", "Anna", "other@example.com", "designer"),
        ("invitation_cancelled", "Anna", "other@example.com", None),
        ("member_invited", "Anna", "berk@example.com", "designer"),
        ("member_joined", "Berk", "Berk", "designer"),
        ("role_changed", "Anna", "Berk", "viewer"),
        ("member_removed", "Anna", "Berk", None),
    ]
    assert token not in str(written)


@pytest.mark.parametrize("role", list(Role))
def test_who_sees_changes_to_people(person: Person, database: Engine, role: Role) -> None:
    owner, member = person("owner"), person("member")
    company = found(owner, "A")
    Workspace(owner, company).project()
    invite(owner, company, "other@example.com")
    add(database, company, member, role)
    seen = kinds(member, company)
    assert "project_created" in seen
    assert bool(ABOUT_PEOPLE & set(seen)) == (role in (Role.OWNER, Role.ADMIN))


def test_refused_changes_leave_no_entry(person: Person, database: Engine) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    add(database, company, berk, "admin")
    work = Workspace(anna, company)
    design = work.design(work.project())
    before = entries(anna, company)
    assert work.save(design, 7, "X").status_code == 409
    assert work.set_status(design, "approved").status_code == 409
    assert invite(anna, company, "anna@example.com").status_code == 409
    assert invite(berk, company, "x@example.com", "owner").status_code == 403
    path = f"/members/{my_id(anna)}"
    assert work.call("DELETE", path).status_code == 409
    assert work.call("PATCH", path, {"role": "viewer"}).status_code == 409
    assert entries(anna, company) == before


def test_pages(person: Person, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(activity, "PAGE", 2)
    anna = person("anna")
    company = found(anna, "A")
    work = Workspace(anna, company)
    for name in ("1", "2", "3"):
        work.project(name)
    first = work.call("GET", "/activity").json()
    assert [item["target"] for item in first["entries"]] == ["3", "2"]
    second = work.call("GET", f"/activity?before={first['next']}").json()
    assert [item["target"] for item in second["entries"]] == ["1", "A"]
    assert second["next"] is None
    for before in (0, 2**63):
        assert work.call("GET", f"/activity?before={before}").status_code == 422


def test_other_companies_and_signed_out_people(person: Person, visitor: Any) -> None:
    anna, berk = person("anna"), person("berk")
    company, other = found(anna, "A"), found(berk, "B")
    path = f"/api/v1/companies/{company['id']}/activity"
    assert berk.get(path).status_code == 404
    assert visitor().get(path).status_code == 401
    assert kinds(berk, other) == ["company_created"]
    with transaction(company_id=other["id"]) as connection:
        assert len(connection.execute(text("SELECT * FROM audit_logs")).all()) == 1


@pytest.mark.parametrize("change", ["UPDATE audit_logs SET target = ''", "DELETE FROM audit_logs"])
def test_entries_cannot_be_changed(person: Person, change: str) -> None:
    company = found(person("anna"), "A")
    with (
        pytest.raises(ProgrammingError, match="permission denied"),
        transaction(company_id=company["id"]) as connection,
    ):
        connection.execute(text(change))
