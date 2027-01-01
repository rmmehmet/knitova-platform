from collections.abc import Callable
from typing import Any

import pytest
from conftest import PASSWORD, Person, add, found, my_id
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import ProgrammingError
from test_designs import Workspace

from knitova_api.companies import activity
from knitova_api.companies.permissions import Role
from knitova_api.database import transaction
from knitova_api.platform import routes
from knitova_api.platform.command import main

PAGES = ("companies", "people", "activity", "logins")
FUNCTIONS = (
    "platform_companies()",
    "platform_people()",
    "platform_activity(NULL, 50)",
    "platform_logins(NULL, 50)",
)


def read(browser: TestClient, page: str) -> Any:
    answer = browser.get(f"/api/v1/platform/{page}")
    assert answer.status_code == 200
    return answer.json()


@pytest.fixture
def admin(person: Person) -> TestClient:
    browser = person("paula")
    main(["add", "Paula@example.com"])
    return browser


def test_only_the_command_makes_and_removes_an_admin(
    person: Person, visitor: Callable[[], TestClient]
) -> None:
    paula = person("paula")
    found(paula, "Own")  # Owning a company gives no access to the platform.
    assert paula.get("/api/v1/me").json()["platform_admin"] is False

    main(["add", "paula@example.com"])
    main(["add", "paula@example.com"])  # Changes nothing.
    assert paula.get("/api/v1/me").json()["platform_admin"] is True
    for page in PAGES:
        read(paula, page)

    main(["remove", "paula@example.com"])
    assert paula.get("/api/v1/me").json()["platform_admin"] is False
    for page in PAGES:
        answer = paula.get(f"/api/v1/platform/{page}")
        assert (answer.status_code, answer.json()) == (404, {"code": "not_found"})
        assert visitor().get(f"/api/v1/platform/{page}").status_code == 401


def test_the_command_needs_a_confirmed_account(visitor: Callable[[], TestClient]) -> None:
    with pytest.raises(SystemExit, match="No confirmed account"):
        main(["add", "nobody@example.com"])
    registration = {"name": "New", "email": "new@example.com", "password": PASSWORD}
    visitor().post("/api/v1/auth/register", json=registration)
    with pytest.raises(SystemExit, match="No confirmed account"):
        main(["add", "new@example.com"])


def test_the_application_cannot_make_an_admin(admin: TestClient, person: Person) -> None:
    berk = my_id(person("berk"))
    for change in (
        f"INSERT INTO platform_admins (user_id) VALUES ('{berk}')",
        f"UPDATE platform_admins SET user_id = '{berk}'",
        "DELETE FROM platform_admins",
        "SELECT * FROM logins",
        "DELETE FROM logins",
    ):
        with (
            pytest.raises(ProgrammingError, match="permission denied"),
            transaction(user_id=berk) as connection,
        ):
            connection.execute(text(change))


def test_the_database_answers_only_to_an_admin(admin: TestClient, person: Person) -> None:
    anna = person("anna")
    found(anna, "A")
    for function in FUNCTIONS:
        query = text(f"SELECT * FROM {function}")
        for user_id in (my_id(anna), None):
            with transaction(user_id=user_id) as connection:
                assert connection.execute(query).all() == []
        with transaction(user_id=my_id(admin)) as connection:
            assert connection.execute(query).all()
    # An admin reads the tables of a company no more than anybody else.
    for table in ("companies", "projects", "designs", "design_versions", "audit_logs"):
        with transaction(user_id=my_id(admin)) as connection:
            assert connection.execute(text(f"SELECT * FROM {table}")).all() == []


def test_companies_and_people(admin: TestClient, person: Person, database: Engine) -> None:
    anna, berk = person("anna"), person("berk")
    first, second = found(anna, "A"), found(berk, "B")
    add(database, first, berk, Role.VIEWER)
    work = Workspace(anna, first)
    design = work.design(work.project())
    work.save(design, 1, "Changed")

    counts = {
        item["name"]: [item[key] for key in ("members", "projects", "designs", "versions")]
        for item in read(admin, "companies")
    }
    assert counts == {"A": [2, 1, 1, 2], "B": [1, 0, 0, 0]}

    people = {item["email"]: item for item in read(admin, "people")}
    assert set(people) == {"paula@example.com", "anna@example.com", "berk@example.com"}
    assert people["paula@example.com"]["companies"] == []
    assert people["paula@example.com"]["platform_admin"] is True
    assert people["berk@example.com"]["companies"] == [
        {"id": first["id"], "name": "A", "role": "viewer"},
        {"id": second["id"], "name": "B", "role": "owner"},
    ]
    assert people["berk@example.com"]["confirmed"] is True


def test_no_page_shows_the_work_of_a_company(admin: TestClient, person: Person) -> None:
    anna = person("anna")
    work = Workspace(anna, found(anna, "A"))
    project = work.project("Secret project")
    design = work.design(project)
    work.save(design, 1, "Secret design")
    work.set_status(design, "in_review", 2, note="Secret note")

    for page in PAGES:
        answer = admin.get(f"/api/v1/platform/{page}").text
        assert "Secret" not in answer, page
        assert project not in answer and design["id"] not in answer, page
        assert "password" not in answer and "argon2" not in answer, page
    newest = read(admin, "activity")["entries"][0]
    assert set(newest) == {"id", "at", "company", "actor", "kind"}
    assert (newest["company"], newest["actor"], newest["kind"]) == ("A", "Anna", "design_sent")


def test_activity_comes_in_pages(
    admin: TestClient, person: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    anna = person("anna")
    for name in ("A", "B", "C"):
        found(anna, name)
    monkeypatch.setattr(routes, "PAGE", 2)
    first = read(admin, "activity")
    assert [item["company"] for item in first["entries"]] == ["C", "B"]
    last = read(admin, f"activity?before={first['next']}")
    assert [item["company"] for item in last["entries"]] == ["A"]
    assert last["next"] is None


def test_logins_are_recorded(admin: TestClient, visitor: Callable[[], TestClient]) -> None:
    for email in ("paula@example.com", "nobody@example.com"):
        wrong = {"email": email, "password": "not the password"}
        assert visitor().post("/api/v1/auth/login", json=wrong).status_code == 401
    entries = read(admin, "logins")["entries"]
    assert [(item["email"], item["worked"]) for item in entries] == [
        (None, False),  # The typed address is not kept: it may be a password.
        ("paula@example.com", False),
        ("paula@example.com", True),
    ]


def test_downloads_are_recorded_for_the_company(admin: TestClient, person: Person) -> None:
    anna = person("anna")
    company = found(anna, "A")
    work = Workspace(anna, company)
    design = work.design(work.project())
    path = f"/designs/{design['id']}/versions"
    assert work.call("GET", f"{path}/1/package").status_code == 200
    assert work.call("GET", f"{path}/9/package").status_code == 404
    entries = work.call("GET", "/activity").json()["entries"]
    downloads = [item for item in entries if item["kind"] == activity.Kind.PACKAGE_DOWNLOADED]
    assert [item["target"] for item in downloads] == [design["latest"]["settings"]["title"]]
    assert read(admin, "activity")["entries"][0]["kind"] == "package_downloaded"
