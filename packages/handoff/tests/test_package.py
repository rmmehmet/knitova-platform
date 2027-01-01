from pathlib import Path

import pytest
from handoff_samples import make_beanie, make_body_only

from handoff import package
from handoff.package import ExportBlockedError, write_package
from knit_engine.pattern import BeaniePattern
from knit_engine.structure import Plain
from knit_engine.validation import CheckCode, ValidationLimits

LIMITS = ValidationLimits()
FILES = [
    "01-cuff.png",
    "02-body.png",
    "03-crown.png",
    "design.json",
    "preview.html",
    "technical-sheet.pdf",
]


def names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


def test_writes_the_complete_package(tmp_path: Path) -> None:
    pattern = make_beanie()

    report = write_package(pattern, LIMITS, tmp_path / "bere", "Kış beresi")

    assert names(tmp_path) == ["bere"]
    assert names(tmp_path / "bere") == FILES
    saved = (tmp_path / "bere" / "design.json").read_text(encoding="utf-8")
    assert BeaniePattern.model_validate_json(saved) == pattern
    assert CheckCode.MACHINE_LIMITS in report.not_checked


def test_pattern_with_an_error_is_not_exported(tmp_path: Path) -> None:
    pattern = make_body_only(((0, 0, 1, 1),), structure=Plain())

    with pytest.raises(ExportBlockedError) as caught:
        write_package(pattern, LIMITS, tmp_path / "bere", "Bere")

    assert [message.code for message in caught.value.report.messages] == [
        CheckCode.COLORS_NEED_JACQUARD
    ]
    assert names(tmp_path) == []


def test_existing_folder_is_left_alone(tmp_path: Path) -> None:
    folder = tmp_path / "bere"
    folder.mkdir()
    (folder / "design.json").write_text("mine", encoding="utf-8")

    with pytest.raises(FileExistsError):
        write_package(make_beanie(), LIMITS, folder, "Bere")

    assert names(folder) == ["design.json"]
    assert (folder / "design.json").read_text(encoding="utf-8") == "mine"


def test_overwrite_replaces_only_package_files(tmp_path: Path) -> None:
    folder = tmp_path / "bere"
    write_package(make_beanie(), LIMITS, folder, "Bere")
    (folder / "notes.txt").write_text("mine", encoding="utf-8")

    write_package(make_body_only(((0, 0),)), LIMITS, folder, "Bere", overwrite=True)

    # Images of sections that no longer exist would mislead the technician.
    assert names(folder) == [
        "01-body.png",
        "design.json",
        "notes.txt",
        "preview.html",
        "technical-sheet.pdf",
    ]
    assert names(tmp_path) == ["bere"]


def test_failed_write_leaves_nothing_behind(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    written: list[Path] = []

    def fail_on_third(path: Path, data: bytes) -> None:
        written.append(path)
        if len(written) == 3:
            raise OSError("disk full")
        path.write_bytes(data)

    monkeypatch.setattr(package, "_write_file", fail_on_third)

    with pytest.raises(OSError, match="disk full"):
        write_package(make_beanie(), LIMITS, tmp_path / "bere", "Bere")

    assert names(tmp_path) == []
