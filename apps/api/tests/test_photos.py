from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from typing import Any

import pytest
from conftest import Person, add, found
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import ProgrammingError
from test_activity import kinds
from test_designs import Workspace

from knitova_api import storage
from knitova_api.companies.permissions import ALLOWED, Permission, Role
from knitova_api.database import transaction
from knitova_api.designs import photos


def picture(file_format: str = "JPEG", size: tuple[int, int] = (900, 600)) -> bytes:
    """A red picture that says where it was taken."""
    exif = Image.Exif()
    exif[0x010F] = "SecretCamera"
    exif.get_ifd(0x8825)[1] = "N"
    buffer = BytesIO()
    Image.new("RGB", size, "#C00000").save(buffer, format=file_format, exif=exif)
    return buffer.getvalue()


class Photos(Workspace):
    """The photos of one design, seen by one person."""

    def __init__(self, browser: TestClient, company: dict[str, Any], design: str) -> None:
        super().__init__(browser, company)
        self.photos = f"/designs/{design}/photos"

    def send(self, data: bytes, view: str = "front") -> Any:
        return self.browser.post(f"{self.path}{self.photos}?view={view}", content=data)

    def sent(self, view: str = "front") -> str:
        answer = self.send(picture(), view)
        assert answer.status_code == 201
        return str(answer.json()["id"])

    def list(self) -> Any:
        return self.call("GET", self.photos).json()


def start(browser: TestClient, company: dict[str, Any]) -> Photos:
    work = Workspace(browser, company)
    return Photos(browser, company, work.design(work.project())["id"])


def files() -> list[Path]:
    return [path for path in storage.FOLDER.rglob("*") if path.is_file()]


def test_add_show_and_remove(person: Person) -> None:
    anna = person("anna")
    company = found(anna, "A")
    work = start(anna, company)
    first, second = work.sent("front"), work.sent("back")
    assert work.list() == [
        {"id": first, "view": "front", "width": 900, "height": 600},
        {"id": second, "view": "back", "width": 900, "height": 600},
    ]
    address = f"{work.photos}/{first}"
    full, small = work.call("GET", address), work.call("GET", f"{address}?size=small")
    assert full.headers["content-type"] == "image/jpeg"
    assert Image.open(BytesIO(full.content)).size == (900, 600)
    assert Image.open(BytesIO(small.content)).size == (480, 320)
    again = anna.get(work.path + address, headers={"If-None-Match": full.headers["etag"]})
    assert (again.status_code, again.content) == (304, b"")

    assert work.call("PATCH", address, {"view": "top"}).status_code == 204
    assert work.call("PATCH", address, {"view": "inside"}).status_code == 422
    assert [photo["view"] for photo in work.list()] == ["top", "back"]
    assert work.call("DELETE", address).status_code == 204
    assert work.call("DELETE", address).status_code == 404
    assert work.call("PATCH", address, {"view": "top"}).status_code == 404
    assert work.call("GET", address).status_code == 404
    assert [photo["id"] for photo in work.list()] == [second]
    assert len(files()) == 2
    assert kinds(anna, company)[-3:] == ["photo_added", "photo_added", "photo_removed"]


@pytest.mark.parametrize("file_format", ["JPEG", "PNG"])
def test_stored_copies_hold_only_the_picture(person: Person, file_format: str) -> None:
    anna = person("anna")
    sent = picture(file_format)
    assert b"SecretCamera" in sent
    assert start(anna, found(anna, "A")).send(sent).status_code == 201
    assert len(files()) == 2
    for path in files():
        assert b"SecretCamera" not in path.read_bytes()
        assert not Image.open(path).getexif()


def test_refused_files_leave_nothing(person: Person, monkeypatch: pytest.MonkeyPatch) -> None:
    anna = person("anna")
    company = found(anna, "A")
    work = start(anna, company)
    before = kinds(anna, company)
    for data in (b"", b"<svg/>", picture()[:200], picture("GIF")):
        answer = work.send(data)
        assert (answer.status_code, answer.json()) == (422, {"code": "photo_unusable"})
    assert work.send(picture(), "inside").status_code == 422
    monkeypatch.setattr(photos, "MAX_FILE_BYTES", 1000)
    answer = work.send(picture())
    assert (answer.status_code, answer.json()) == (413, {"code": "photo_too_large"})
    assert (work.list(), files(), kinds(anna, company)) == ([], [], before)


def test_a_failure_while_storing_leaves_nothing(
    person: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    anna = person("anna")
    work = start(anna, found(anna, "A"))
    save: Callable[[str, bytes], None] = storage.save

    def full_disk(name: str, data: bytes) -> None:
        if "small" in name:
            raise OSError("disk full")
        save(name, data)

    monkeypatch.setattr(storage, "save", full_disk)
    with pytest.raises(OSError, match="disk full"):
        work.send(picture())
    assert (work.list(), files()) == ([], [])


def test_a_design_has_a_limited_number_of_photos(
    person: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(photos, "MAX_PHOTOS", 2)
    anna = person("anna")
    work = start(anna, found(anna, "A"))
    work.sent()
    work.sent()
    answer = work.send(picture())
    assert (answer.status_code, answer.json()) == (409, {"code": "too_many_photos"})
    assert len(files()) == 4


def test_photos_disappear_with_their_design_or_project(person: Person) -> None:
    anna = person("anna")
    company = found(anna, "A")
    work = Workspace(anna, company)
    project, other = work.project(), work.project()
    designs = [work.design(project)["id"], work.design(project)["id"], work.design(other)["id"]]
    for design in designs:
        Photos(anna, company, design).sent()
    work.call("DELETE", f"/designs/{designs[0]}")
    assert len(files()) == 4
    work.call("DELETE", f"/projects/{project}")
    assert len(files()) == 2
    assert len(Photos(anna, company, designs[2]).list()) == 1


@pytest.mark.parametrize("role", list(Role))
def test_what_each_role_may_do(person: Person, database: Engine, role: Role) -> None:
    owner, member = person("owner"), person("member")
    company = found(owner, "A")
    add(database, company, member, role)
    own = start(owner, company)
    photo = own.sent()
    work = Photos(member, company, own.photos.split("/")[2])
    may = role in ALLOWED[Permission.EDIT_DESIGNS]
    address = f"{work.photos}/{photo}"
    assert len(work.list()) == 1
    assert work.call("GET", address).status_code == 200
    assert work.send(picture()).status_code == (201 if may else 403)
    assert work.call("PATCH", address, {"view": "side"}).status_code == (204 if may else 403)
    assert work.call("DELETE", address).status_code == (204 if may else 403)


def test_other_companies_and_signed_out_people(person: Person, visitor: Any) -> None:
    anna, berk = person("anna"), person("berk")
    company, other = found(anna, "A"), found(berk, "B")
    work = start(anna, company)
    photo = work.sent()
    design = work.photos.split("/")[2]
    own = start(berk, other)
    own_photos = own.photos
    calls: list[tuple[str, str, Any]] = [
        ("GET", "", None),
        ("GET", f"/{photo}", None),
        ("GET", f"/{photo}?size=small", None),
        ("PATCH", f"/{photo}", {"view": "side"}),
        ("DELETE", f"/{photo}", None),
    ]
    for method, path, body in calls:
        assert Workspace(visitor(), company).call(method, work.photos + path, body).status_code == (
            401
        )
        for outsider in (Workspace(berk, company), Workspace(berk, other)):
            assert outsider.call(method, work.photos + path, body).status_code == 404
        if path:  # Nor through a design of his own.
            assert Workspace(berk, other).call(method, own_photos + path, body).status_code == 404
    assert Photos(visitor(), company, design).send(picture()).status_code == 401
    for workspace in (company, other):
        assert Photos(berk, workspace, design).send(picture()).status_code == 404
    assert len(work.list()) == 1
    assert len(files()) == 2


def test_the_database_itself_protects_photos(person: Person) -> None:
    anna, berk = person("anna"), person("berk")
    company, other = found(anna, "A"), found(berk, "B")
    start(anna, company).sent()
    with transaction(company_id=other["id"]) as connection:
        assert connection.execute(text("SELECT * FROM assets")).all() == []
    with (
        pytest.raises(ProgrammingError, match="permission denied"),
        transaction(company_id=company["id"]) as connection,
    ):
        connection.execute(text("UPDATE assets SET sha256 = ''"))
