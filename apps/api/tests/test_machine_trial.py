from io import BytesIO
from typing import Any
from zipfile import ZipFile

import pytest
from conftest import Person, found
from test_activity import kinds
from test_calculation import request
from test_designs import Workspace

VALUES = {"gauge": 12, "carrier": 3, "speed": 1, "stitch_length": 10}


def ask(work: Workspace, body: dict[str, Any], **values: Any) -> Any:
    design = work.call("POST", "/designs", body | {"project_id": work.project()}).json()
    query = "&".join(f"{name}={value}" for name, value in (VALUES | values).items())
    return work.call("GET", f"/designs/{design['id']}/versions/1/machine-trial?{query}")


def test_files_come_with_a_warning_and_are_recorded(person: Person) -> None:
    anna = person("anna")
    company = found(anna, "A")
    answer = ask(Workspace(anna, company), request("plain.toml"), language="tr")
    assert answer.status_code == 200
    with ZipFile(BytesIO(answer.content)) as files:
        names = files.namelist()
        assert names == ["NOT-TESTED.txt", "TRIAL_DUZ_BERE_ORNEK.000", "TRIAL_DUZ_BERE_ORNEK.DOT"]
        assert "Makineye vermeyin" in files.read(names[0]).decode("utf-8")
        assert b"GAUGE=12G\nWIDTH=160\nCOURSES=360\nCARRIER=3\n" in files.read(names[1])
    assert kinds(anna, company)[-1] == "machine_trial_downloaded"


def test_refusals_are_explained_and_not_recorded(person: Person) -> None:
    anna = person("anna")
    company = found(anna, "A")
    work = Workspace(anna, company)
    answer = ask(work, request("motif.toml"))
    assert answer.status_code == 422
    assert "jacquard" in answer.json()["messages"][0]

    too_wide = request("plain.toml")
    too_wide["settings"]["limits"] = {"machine": {"name": "M", "needles": 100}}
    answer = ask(work, too_wide)
    assert answer.status_code == 422
    assert any("needles" in message for message in answer.json()["messages"])
    assert "machine_trial_downloaded" not in kinds(anna, company)


@pytest.mark.parametrize("name", list(VALUES))
@pytest.mark.parametrize("value", ["0", "1000", "x", ""])
def test_unusable_values_name_the_field(person: Person, name: str, value: str) -> None:
    anna = person("anna")
    answer = ask(Workspace(anna, found(anna, "A")), request("plain.toml"), **{name: value})
    assert (answer.status_code, answer.json()["fields"]) == (422, [name])
