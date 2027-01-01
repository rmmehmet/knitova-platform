import base64
import tomllib
from io import BytesIO
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from knitova_api.main import app

EXAMPLES = Path(__file__).parents[3] / "fixtures" / "example"
client = TestClient(app, base_url="http://127.0.0.1")


def request(name: str, language: str = "en") -> dict[str, Any]:
    body: dict[str, Any] = {
        "settings": tomllib.loads((EXAMPLES / name).read_text("utf-8")),
        "language": language,
    }
    if "motif" in body["settings"]:
        image = (EXAMPLES / "motif.png").read_bytes()
        body["motif_base64"] = base64.b64encode(image).decode()
    return body


def test_preview_of_a_double_beanie() -> None:
    answer = client.post("/api/v1/designs/preview", json=request("plain.toml"))

    assert answer.status_code == 200
    data = answer.json()
    (body,) = data["sections"]
    assert (body["stitches"], body["rows"]) == (160, 360)
    assert (body["width_mm"], body["height_mm"]) == (400, 600)
    assert [(line["kind"], line["height_mm"]) for line in data["lines"]] == [
        ("bottom_edge", 300),
        ("turn_up", 370),
        ("turn_up", 230),
    ]
    assert data["not_checked"] == ["Colours per row", "Machine limits"]
    assert data["can_export"] is True
    image = Image.open(BytesIO(base64.b64decode(body["png_base64"])))
    assert image.size == (160, 360)


def test_preview_of_a_motif() -> None:
    data = client.post("/api/v1/designs/preview", json=request("motif.toml")).json()

    assert [section["kind"] for section in data["sections"]] == ["cuff", "body", "crown", "crown"]
    assert [color["display_hex"] for color in data["colors"]] == ["#F4F1EA", "#1B2A49", "#B3202A"]


def test_preview_shows_errors_that_block_the_package() -> None:
    body = request("motif.toml")
    body["settings"]["limits"]["max_colors_per_row"] = 1

    data = client.post("/api/v1/designs/preview", json=body).json()

    assert data["can_export"] is False
    assert {problem["severity"] for problem in data["problems"]} == {"error", "warning"}
    assert client.post("/api/v1/designs/package", json=body).status_code == 422


def test_package_contains_every_file() -> None:
    answer = client.post("/api/v1/designs/package", json=request("plain.toml", "tr"))

    assert answer.headers["content-type"] == "application/zip"
    with ZipFile(BytesIO(answer.content)) as package:
        assert set(package.namelist()) == {
            "01-body.png",
            "design.json",
            "preview.html",
            "technical-sheet.pdf",
        }
        assert "Kıvrım" in package.read("preview.html").decode()


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"layers": 7}, "layers"),
        ({"surprise": 1}, "surprise"),
        ({"turn_up_mm": 400}, "turn-up"),
    ],
)
def test_wrong_settings_are_explained(change: dict[str, Any], expected: str) -> None:
    body = request("plain.toml")
    body["settings"] |= change

    answer = client.post("/api/v1/designs/preview", json=body)

    assert answer.status_code == 422
    assert any(expected in message for message in answer.json()["messages"])


@pytest.mark.parametrize("image", [None, "%%%", base64.b64encode(b"text").decode()])
def test_motif_without_a_usable_image(image: str | None) -> None:
    body = request("motif.toml")
    body["motif_base64"] = image

    answer = client.post("/api/v1/designs/preview", json=body)

    assert answer.status_code == 422
    assert "image" in answer.json()["messages"][0]


def test_other_hosts_are_refused() -> None:
    assert client.get("/api/v1/health", headers={"host": "evil.example"}).status_code == 400
    assert client.get("/api/v1/health").json() == {"status": "ok"}
