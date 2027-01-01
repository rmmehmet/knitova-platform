import base64
import json
import tomllib
from io import BytesIO
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pytest
from conftest import Person, found
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfReader

EXAMPLES = Path(__file__).parents[3] / "fixtures" / "example"


@pytest.fixture
def client(person: Person) -> TestClient:
    """A signed-in member. Addresses start inside the company."""
    browser = person("anna")
    browser.base_url = browser.base_url.join(f"/api/v1/companies/{found(browser, 'A')['id']}/")
    return browser


def download_package(client: TestClient, body: dict[str, Any]) -> Any:
    """Save the design in a new project and download its package."""
    project = client.post("projects", json={"name": "P"}).json()["id"]
    design = client.post("designs", json=body | {"project_id": project}).json()["id"]
    return client.get(f"designs/{design}/versions/1/package", params={"language": body["language"]})


def request(name: str, language: str = "en") -> dict[str, Any]:
    body: dict[str, Any] = {
        "settings": tomllib.loads((EXAMPLES / name).read_text("utf-8")),
        "language": language,
    }
    if "motif" in body["settings"]:
        image = (EXAMPLES / "motif.png").read_bytes()
        body["motif_base64"] = base64.b64encode(image).decode()
    return body


def test_preview_of_a_double_beanie(client: TestClient) -> None:
    answer = client.post("designs/preview", json=request("plain.toml"))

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
    assert data["not_checked"] == [
        "Colours per row",
        "Needles",
        "Yarn carriers",
        "Other machine limits",
    ]
    assert data["can_export"] is True
    image = Image.open(BytesIO(base64.b64decode(body["png_base64"])))
    assert image.size == (160, 360)


def test_preview_of_a_motif(client: TestClient) -> None:
    data = client.post("designs/preview", json=request("motif.toml")).json()

    assert [section["kind"] for section in data["sections"]] == ["cuff", "body", "crown", "crown"]
    assert [color["display_hex"] for color in data["colors"]] == ["#F4F1EA", "#1B2A49", "#B3202A"]


def test_preview_shows_errors_that_block_the_package(client: TestClient) -> None:
    body = request("motif.toml")
    body["settings"]["limits"]["max_colors_per_row"] = 1

    data = client.post("designs/preview", json=body).json()

    assert data["can_export"] is False
    assert {problem["severity"] for problem in data["problems"]} == {"error", "warning"}
    assert download_package(client, body).status_code == 422


def test_package_contains_every_file(client: TestClient) -> None:
    answer = download_package(client, request("plain.toml", "tr"))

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
def test_wrong_settings_are_explained(
    client: TestClient, change: dict[str, Any], expected: str
) -> None:
    body = request("plain.toml")
    body["settings"] |= change

    answer = client.post("designs/preview", json=body)

    assert answer.status_code == 422
    assert any(expected in message for message in answer.json()["messages"])


@pytest.mark.parametrize("image", [None, "%%%", base64.b64encode(b"text").decode()])
def test_motif_without_a_usable_image(client: TestClient, image: str | None) -> None:
    body = request("motif.toml")
    body["motif_base64"] = image

    answer = client.post("designs/preview", json=body)

    assert answer.status_code == 422
    assert "image" in answer.json()["messages"][0]


def test_other_hosts_are_refused(visitor: Any) -> None:
    assert visitor().get("/api/v1/health", headers={"host": "evil.example"}).status_code == 400
    assert visitor().get("/api/v1/health").json() == {"status": "ok"}


def test_preview_returns_the_motif_for_editing(client: TestClient) -> None:
    motif = client.post("designs/preview", json=request("motif.toml")).json()["motif"]

    assert motif["colors"] == ["#F4F1EA", "#1B2A49", "#B3202A"]
    assert {len(row) for row in motif["rows"]} == {25}
    assert set("".join(motif["rows"])) == set("012")
    assert motif["image_rows"] == len(motif["rows"])
    assert motif["width_mm"] == 125
    assert client.post("designs/preview", json=request("plain.toml")).json()["motif"] is None


def test_corrections_are_saved_and_reach_the_package(client: TestClient) -> None:
    body = request("motif.toml")
    motif = client.post("designs/preview", json=body).json()["motif"]
    rows = list(motif["rows"])
    new = "2" if rows[3][:1] != "2" else "1"
    rows[3] = new * 3 + rows[3][3:]
    grid = {"colors": motif["colors"], "rows": rows}
    body["settings"]["motif"]["grid"] = grid

    project = client.post("projects", json={"name": "P"}).json()["id"]
    design = client.post("designs", json=body | {"project_id": project}).json()
    package = client.get(f"designs/{design['id']}/versions/1/package")

    assert design["latest"]["settings"]["motif"]["grid"] == grid
    assert client.post("designs/preview", json=body).json()["motif"]["rows"] == rows
    with ZipFile(BytesIO(package.content)) as files:
        pattern = json.loads(files.read("design.json"))
    cells = find_body_cells(pattern)
    for start in (0, 25):  # The first repeats.
        assert cells[3][start : start + 25] == [int(cell, 16) for cell in rows[3]]


def find_body_cells(document: dict[str, Any]) -> Any:
    pattern = document.get("pattern", document)
    return next(part["cells"] for part in pattern["sections"] if part["kind"] == "body")


def test_wrong_corrections_are_explained(client: TestClient) -> None:
    body = request("motif.toml")
    body["settings"]["motif"]["grid"] = {"colors": ["#FFFFFF"], "rows": ["01"]}

    answer = client.post("designs/preview", json=body)

    assert answer.status_code == 422
    assert "motif.grid" in answer.text


def test_yarns_are_saved_and_reach_the_package(client: TestClient) -> None:
    body = request("motif.toml")
    yarns = [{"color": "#B3202A", "name": "Red <wool> & silk", "yarn_reference": "RW-7"}]
    body["settings"]["motif"]["yarns"] = yarns

    preview = client.post("designs/preview", json=body).json()
    package = download_package(client, body)

    assert preview["motif"]["yarns"] == [None, None, 0]
    assert preview["motif"]["colors"][2] == "#B3202A"
    assert preview["colors"][2] == {
        "name": "Red <wool> & silk",
        "display_hex": "#B3202A",
        "yarn_reference": "RW-7",
    }
    assert preview["colors"][0]["yarn_reference"] is None
    with ZipFile(BytesIO(package.content)) as files:
        page = files.read("preview.html").decode()
        sheet = "".join(
            part.extract_text()
            for part in PdfReader(BytesIO(files.read("technical-sheet.pdf"))).pages
        )
    assert "Red &lt;wool&gt; &amp; silk" in page and "RW-7" in page
    assert "Red <wool> & silk" in " ".join(sheet.split()) and "RW-7" in sheet


def test_a_design_is_checked_against_its_machine(client: TestClient) -> None:
    body = request("plain.toml")
    machine = {"name": "Hall 1", "gauge": "12", "needles": 160, "yarn_carriers": 1}
    limits = body["settings"].get("limits", {})
    body["settings"]["limits"] = limits | {"machine": machine}
    fits = client.post("designs/preview", json=body).json()
    assert fits["can_export"] is True
    assert "Needles" not in fits["not_checked"] and "Yarn carriers" not in fits["not_checked"]

    machine["needles"] = 159
    refused = client.post("designs/preview", json=body).json()
    assert refused["can_export"] is False
    assert any("needles of the chosen machine" in item["heading"] for item in refused["problems"])
