import base64
from collections.abc import Callable
from io import BytesIO
from typing import Any

import cv2
import numpy as np
import pytest
from conftest import Person, add, found
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.engine import Engine
from test_photos import Photos, start

from knitova_api import storage

ALL = {"left": 0, "top": 0, "right": 900, "bottom": 800, "crown": "up"}


def drawn_beanie() -> bytes:
    """A drawn beanie, 600 by 600 pixels, with a turn-up of 200. It is not a photo."""
    picture = np.full((800, 900, 3), (225, 222, 215), np.uint8)
    cv2.ellipse(picture, (450, 350), (288, 250), 0, 180, 360, (30, 45, 95), cv2.FILLED)
    cv2.rectangle(picture, (162, 350), (738, 699), (30, 45, 95), cv2.FILLED)
    cv2.rectangle(picture, (150, 500), (749, 699), (30, 45, 95), cv2.FILLED)
    cv2.rectangle(picture, (150, 497), (749, 502), (10, 15, 35), cv2.FILLED)
    buffer = BytesIO()
    Image.fromarray(picture).save(buffer, "PNG")
    return buffer.getvalue()


def opened(person: Person) -> tuple[dict[str, Any], Photos, str]:
    anna = person("anna")
    company = found(anna, "A")
    work = start(anna, company)
    return company, work, f"{work.photos}/{work.send(drawn_beanie()).json()['id']}"


def test_a_beanie_is_read(person: Person) -> None:
    _, work, photo = opened(person)
    answer = work.call("POST", f"{photo}/beanie", ALL | {"width_mm": 200})
    assert answer.status_code == 200
    body = answer.json()
    assert body["turn_up_mm"] == pytest.approx(67, abs=2)
    assert body["length_mm"] == pytest.approx(267, abs=5)  # 200 folded, and the turn-up again.
    assert body["fold_line"] is not None
    assert body["color_hex"].startswith(("#1", "#2"))
    # The drawing has no stitches, so none are reported.
    assert (body["columns_per_10cm"], body["rows_per_10cm"]) == (None, None)
    assert body["notes"] == ["columns_unclear", "rows_unclear"]


def test_a_motif_is_cut_out(person: Person) -> None:
    _, work, photo = opened(person)
    marked = {"left": 400, "top": 550, "right": 500, "bottom": 600}
    answer = work.call("POST", f"{photo}/motif", marked)
    image = Image.open(BytesIO(base64.b64decode(answer.json()["png_base64"])))
    assert (image.format, image.size) == ("PNG", (100, 50))


def test_a_photo_without_a_clear_beanie(person: Person) -> None:
    _, work, photo = opened(person)
    empty = {"left": 0, "top": 0, "right": 140, "bottom": 140, "width_mm": 200}
    answer = work.call("POST", f"{photo}/beanie", empty)
    assert (answer.status_code, answer.json()) == (422, {"code": "photo_unclear"})


@pytest.mark.parametrize(
    "change",
    [{"width_mm": 0}, {"left": -1}, {"right": 0}, {"bottom": 0}, {"crown": "inside"}],
)
def test_input_that_makes_no_sense(person: Person, change: dict[str, Any]) -> None:
    _, work, photo = opened(person)
    body = ALL | {"width_mm": 200} | change
    assert work.call("POST", f"{photo}/beanie", body).status_code == 422


def test_only_people_who_edit_the_design(
    person: Person, database: Engine, visitor: Callable[[], TestClient]
) -> None:
    company, _, photo = opened(person)
    path = f"/api/v1/companies/{company['id']}{photo}/motif"
    for role, status in (("designer", 200), ("technician", 403), ("viewer", 403)):
        member = person(role)
        add(database, company, member, role)
        assert member.post(path, json=ALL).status_code == status, role
    assert visitor().post(path, json=ALL).status_code == 401

    # Another company cannot reach the photo, not even through its own address.
    berk = person("berk")
    other = found(berk, "B")
    assert berk.post(path, json=ALL).status_code == 404
    own = f"/api/v1/companies/{other['id']}{photo}/motif"
    assert berk.post(own, json=ALL).status_code == 404


def test_a_photo_whose_file_is_lost(person: Person) -> None:
    _, work, photo = opened(person)
    for path in storage.FOLDER.rglob("*-full.jpg"):
        path.unlink()
    assert work.call("POST", f"{photo}/motif", ALL).status_code == 404
