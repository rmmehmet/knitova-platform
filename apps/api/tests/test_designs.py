import base64
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import pytest
from conftest import Person, add, found
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError, ProgrammingError
from test_calculation import EXAMPLES, request

from knitova_api.companies.permissions import ALLOWED, Permission, Role
from knitova_api.database import transaction

MACHINE_VALUES = "gauge=12&carrier=3&speed=1&stitch_length=10"


class Workspace:
    """The projects and designs of one company, seen by one person."""

    def __init__(self, browser: TestClient, company: dict[str, Any]) -> None:
        self.browser = browser
        self.path = f"/api/v1/companies/{company['id']}"

    def call(self, method: str, path: str, body: Any = None) -> Any:
        return self.browser.request(method, f"{self.path}{path}", json=body)

    def project(self, name: str = "Winter") -> str:
        answer = self.call("POST", "/projects", {"name": name, "customer": "Shop"})
        assert answer.status_code == 201
        return str(answer.json()["id"])

    def design(self, project: str, name: str = "plain.toml") -> dict[str, Any]:
        answer = self.call("POST", "/designs", request(name) | {"project_id": project})
        assert answer.status_code == 201
        created: dict[str, Any] = answer.json()
        return created

    def save(self, design: dict[str, Any], parent: int, title: str) -> Any:
        body: dict[str, Any] = request("plain.toml") | {"parent": parent}
        body["settings"]["title"] = title
        return self.call("POST", f"/designs/{design['id']}/versions", body)

    def set_status(
        self, design: dict[str, Any], status: str, version: int = 1, note: str | None = None
    ) -> Any:
        """A return gets a reason unless the test states another note."""
        if note is None:
            note = "Too wide" if status == "draft" else ""
        body = {"status": status, "version": version, "note": note}
        return self.call("PATCH", f"/designs/{design['id']}", body)


def test_projects(person: Person) -> None:
    anna = person("anna")
    work = Workspace(anna, found(anna, "A"))
    project = work.project()
    change = {"name": "Spring", "customer": "", "description": "Two\nlines"}
    assert work.call("PATCH", f"/projects/{project}", change).status_code == 200
    (listed,) = work.call("GET", "/projects").json()
    assert {key: listed[key] for key in change} == change
    work.design(project)
    assert work.call("DELETE", f"/projects/{project}").status_code == 204
    assert work.call("GET", "/projects").json() == []
    assert work.call("GET", "/designs").json() == []


def test_a_design_comes_back_as_it_was_saved(person: Person) -> None:
    anna = person("anna")
    work = Workspace(anna, found(anna, "A"))
    created = work.design(work.project(), "motif.toml")
    design = work.call("GET", f"/designs/{created['id']}").json()
    assert design == created
    sent = request("motif.toml")
    assert list(design["latest"]["settings"].items()) == list(sent["settings"].items())
    image = (EXAMPLES / "motif.png").read_bytes()
    assert base64.b64decode(design["latest"]["motif_base64"]) == image
    (listed,) = work.call("GET", "/designs").json()
    assert (listed["title"], listed["version"]) == (sent["settings"]["title"], 1)


def test_versions_are_kept(person: Person, database: Engine) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    add(database, company, berk, "designer")
    design = Workspace(anna, company).design(Workspace(anna, company).project())
    work = Workspace(berk, company)
    saved = work.save(design, 1, "Second")
    assert saved.status_code == 201
    assert [(item["number"], item["author"]) for item in saved.json()["versions"]] == [
        (2, "Berk"),
        (1, "Anna"),
    ]
    first = work.call("GET", f"/designs/{design['id']}/versions/1").json()
    assert first == design["latest"]
    (listed,) = work.call("GET", "/designs").json()
    assert (listed["title"], listed["version"]) == ("Second", 2)
    assert work.call("GET", f"/designs/{design['id']}/versions/3").status_code == 404


def test_saving_at_the_same_time_loses_nothing(person: Person, database: Engine) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    add(database, company, berk, "designer")
    first, second = Workspace(anna, company), Workspace(berk, company)
    design = first.design(first.project())
    for parent in range(1, 5):
        with ThreadPoolExecutor(2) as pool:
            answers = [
                answer.result()
                for answer in (
                    pool.submit(first.save, design, parent, "Anna's"),
                    pool.submit(second.save, design, parent, "Berk's"),
                )
            ]
        assert sorted(answer.status_code for answer in answers) == [201, 409]
        (refused,) = (answer for answer in answers if answer.status_code == 409)
        assert refused.json() == {"code": "version_conflict"}
    assert len(first.call("GET", f"/designs/{design['id']}").json()["versions"]) == 5


def test_review(person: Person) -> None:
    anna = person("anna")
    work = Workspace(anna, found(anna, "A"))
    design = work.design(work.project())
    answer = work.set_status(design, "approved")
    assert (answer.status_code, answer.json()) == (409, {"code": "status_changed"})
    assert work.set_status(design, "in_review").json()["status"] == "in_review"
    assert work.set_status(design, "draft").status_code == 200
    work.set_status(design, "in_review")
    assert work.set_status(design, "approved").json()["status"] == "approved"

    assert work.save(design, 1, "Changed").json()["status"] == "draft"
    answer = work.set_status(design, "in_review", version=1)
    assert (answer.status_code, answer.json()) == (409, {"code": "version_conflict"})


def test_every_review_step_is_kept_with_its_note(person: Person, database: Engine) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    add(database, company, berk, Role.TECHNICIAN)
    work, technician = Workspace(anna, company), Workspace(berk, company)
    design = work.design(work.project())
    assert design["reviews"] == []

    work.set_status(design, "in_review", note="  Please check the cuff.\nThanks ")
    assert (
        technician.set_status(design, "draft", note="Float too long in row 12").status_code == 200
    )
    work.save(design, 1, "Changed")
    work.set_status(design, "in_review", version=2)
    answer = technician.set_status(design, "approved", version=2, note="Good").json()

    steps = [(step["status"], step["version"], step["note"]) for step in answer["reviews"]]
    assert steps == [
        ("approved", 2, "Good"),
        ("in_review", 2, ""),
        ("draft", 1, "Float too long in row 12"),
        ("in_review", 1, "Please check the cuff.\nThanks"),
    ]
    assert answer["reviews"][0]["author"] != answer["reviews"][1]["author"]
    assert work.call("GET", f"/designs/{design['id']}").json() == answer
    assert work.call("DELETE", f"/designs/{design['id']}").status_code == 204


@pytest.mark.parametrize("note", ["", "  \n "])
def test_returning_needs_a_reason(person: Person, note: str) -> None:
    anna = person("anna")
    work = Workspace(anna, found(anna, "A"))
    design = work.design(work.project())
    work.set_status(design, "in_review")

    answer = work.set_status(design, "draft", note=note)

    assert (answer.status_code, answer.json()) == (422, {"code": "note_needed"})
    unchanged = work.call("GET", f"/designs/{design['id']}").json()
    assert unchanged["status"] == "in_review"
    assert len(unchanged["reviews"]) == 1


def test_unusable_designs_are_not_stored(person: Person) -> None:
    anna = person("anna")
    work = Workspace(anna, found(anna, "A"))
    project = work.project()
    design = work.design(project)
    wrong = request("plain.toml")
    wrong["settings"]["turn_up_mm"] = 400
    answer = work.call("POST", "/designs", wrong | {"project_id": project})
    assert answer.status_code == 422
    assert "turn-up" in answer.json()["messages"][0]
    path = f"/designs/{design['id']}/versions"
    assert work.call("POST", path, wrong | {"parent": 1}).status_code == 422
    image = request("motif.toml") | {"project_id": project, "motif_base64": "%%%"}
    assert work.call("POST", "/designs", image).status_code == 422
    assert len(work.call("GET", "/designs").json()) == 1


@pytest.mark.parametrize("role", list(Role))
def test_what_each_role_may_do(person: Person, database: Engine, role: Role) -> None:
    owner, member = person("owner"), person("member")
    company = found(owner, "A")
    add(database, company, member, role)
    own, work = Workspace(owner, company), Workspace(member, company)
    project = own.project()
    design = own.design(project)
    address = f"/designs/{design['id']}"

    def expect(permission: Permission, success: int) -> int:
        return success if role in ALLOWED[permission] else 403

    for path in ("/projects", "/designs", address, f"{address}/versions/1"):
        assert work.call("GET", path).status_code == 200
    assert work.call("POST", "/designs/preview", request("plain.toml")).status_code == 200
    answer = work.call("GET", f"{address}/versions/1/package")
    assert answer.status_code == expect(Permission.EXPORT_DESIGNS, 200)
    answer = work.call("GET", f"{address}/versions/1/machine-trial?{MACHINE_VALUES}")
    assert answer.status_code == expect(Permission.EXPORT_DESIGNS, 200)

    edit = Permission.EDIT_DESIGNS
    assert work.call("POST", "/projects", {"name": "X"}).status_code == expect(edit, 201)
    answer = work.call("PATCH", f"/projects/{project}", {"name": "X"})
    assert answer.status_code == expect(edit, 200)
    answer = work.call("POST", "/designs", request("plain.toml") | {"project_id": project})
    assert answer.status_code == expect(edit, 201)
    assert work.save(design, 1, "X").status_code == expect(edit, 201)
    version = own.call("GET", address).json()["latest"]["number"]
    answer = work.set_status(design, "in_review", version)
    assert answer.status_code == expect(edit, 200)
    own.set_status(design, "in_review", version)
    answer = work.set_status(design, "draft", version)
    assert answer.status_code == expect(Permission.REVIEW_DESIGNS, 200)
    own.set_status(design, "in_review", version)
    answer = work.set_status(design, "approved", version)
    assert answer.status_code == expect(Permission.REVIEW_DESIGNS, 200)
    assert work.call("DELETE", address).status_code == expect(edit, 204)
    assert work.call("DELETE", f"/projects/{project}").status_code == expect(edit, 204)


def test_other_companies_and_signed_out_people(person: Person, visitor: Any) -> None:
    anna, berk = person("anna"), person("berk")
    company = found(anna, "A")
    work = Workspace(anna, company)
    project = work.project()
    design = work.design(project)
    address = f"/designs/{design['id']}"
    plain = request("plain.toml")
    calls: list[tuple[str, str, Any]] = [
        ("GET", "/projects", None),
        ("POST", "/projects", {"name": "X"}),
        ("PATCH", f"/projects/{project}", {"name": "X"}),
        ("DELETE", f"/projects/{project}", None),
        ("GET", "/designs", None),
        ("POST", "/designs", plain | {"project_id": project}),
        ("POST", "/designs/preview", plain),
        ("GET", address, None),
        ("PATCH", address, {"status": "in_review", "version": 1}),
        ("DELETE", address, None),
        ("POST", f"{address}/versions", plain | {"parent": 1}),
        ("GET", f"{address}/versions/1", None),
        ("GET", f"{address}/versions/1/package", None),
        ("GET", f"{address}/versions/1/machine-trial?{MACHINE_VALUES}", None),
    ]
    own = found(berk, "B")
    for method, path, body in calls:
        assert Workspace(visitor(), company).call(method, path, body).status_code == 401, path
        answer = Workspace(berk, company).call(method, path, body)
        assert (answer.status_code, answer.json()) == (404, {"code": "not_found"}), path
        if project in path or design["id"] in path or path == "/designs" and body:
            # The same things through Berk's own company do not exist either.
            assert Workspace(berk, own).call(method, path, body).status_code == 404, path
    assert work.call("GET", address).json() == design


def test_the_database_itself_protects_designs(person: Person) -> None:
    anna, berk = person("anna"), person("berk")
    first, second = found(anna, "A"), found(berk, "B")
    work = Workspace(anna, first)
    project = work.project()
    work.set_status(work.design(project), "in_review")
    for table in ("projects", "designs", "design_versions", "reviews"):
        with transaction(company_id=second["id"]) as connection:
            assert connection.execute(text(f"SELECT * FROM {table}")).all() == []
        with transaction(company_id=first["id"]) as connection:
            assert len(connection.execute(text(f"SELECT * FROM {table}")).all()) == 1
    for change in (
        "UPDATE design_versions SET number = 9",
        "DELETE FROM design_versions",
        "UPDATE reviews SET note = 'x'",
        "DELETE FROM reviews",
    ):
        with (
            pytest.raises(ProgrammingError, match="permission denied"),
            transaction(company_id=first["id"]) as connection,
        ):
            connection.execute(text(change))
    with (
        pytest.raises(IntegrityError),
        transaction(company_id=second["id"]) as connection,
    ):
        connection.execute(
            text(
                "INSERT INTO designs (id, company_id, project_id, status)"
                " VALUES (:id, :company, :project, 'draft')"
            ),
            {"id": uuid4(), "company": second["id"], "project": project},
        )
