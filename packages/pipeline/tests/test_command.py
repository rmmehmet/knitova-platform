import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pipeline.command import main

ROOT = Path(__file__).parents[3]
EXAMPLES = ROOT / "fixtures" / "example"


@pytest.fixture
def workplace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty folder with a copy of the examples, used as current folder."""
    shutil.copytree(EXAMPLES, tmp_path / "settings")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def change(folder: Path, name: str, old: str, new: str) -> str:
    path = folder / "settings" / name
    text = path.read_text("utf-8")
    assert old in text
    path.write_text(text.replace(old, new), "utf-8")
    return str(path)


@pytest.mark.parametrize("name", ["plain", "motif"])
def test_example_writes_a_complete_package(
    workplace: Path, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    assert main([f"settings/{name}.toml"]) == 0

    folder = workplace / "output" / name
    names = {path.name for path in folder.iterdir()}
    assert {"design.json", "technical-sheet.pdf", "preview.html"} <= names
    assert json.loads((folder / "design.json").read_text("utf-8"))["construction"] == "flat_seamed"
    printed = capsys.readouterr().out
    assert "Kontrol edilmedi" in printed
    assert "Diğer makine sınırları" in printed
    assert str(Path("output") / name) in printed


def test_prints_size_difference_and_problems(
    workplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = change(workplace, "plain.toml", "width_mm = 400", "width_mm = 401")

    assert main([path]) == 0

    printed = capsys.readouterr().out
    assert "Gövde: 160 ilmek × 360 sıra, 400,0 × 600,0 mm" in printed
    assert "en -1,0 mm, boy +0,0 mm" in printed
    assert "Örgü sıklığı onaylanmamış" in printed


def test_prints_repeats_that_are_cut_off(
    workplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = change(workplace, "motif.toml", "stitches = 25", "stitches = 30")

    assert main([path]) == 0

    assert "Yarım kalan motif: 10 ilmek" in capsys.readouterr().out


def test_english(workplace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["settings/plain.toml", "--language", "en"]) == 0

    assert "Body: 160 stitches × 360 rows" in capsys.readouterr().out
    assert "Turn-up" in (workplace / "output/plain/preview.html").read_text("utf-8")


def test_existing_folder_needs_overwrite(
    workplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    arguments = ["settings/plain.toml", "--output", "somewhere/new"]
    assert main(arguments) == 0

    assert main(arguments) == 1
    assert "--overwrite" in capsys.readouterr().err
    assert main([*arguments, "--overwrite"]) == 0


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("turn_up_mm", "turnup_mm", "turnup_mm"),
        ("layers = 2", "", "layers"),
        ("layers = 2", "layers = 3", "layers"),
        ("height_mm = 600", "height_mm = -5", "body.height_mm"),
        ("width_mm = 400", "width_mm = ", "TOML"),
        ("turn_up_mm = 70", "turn_up_mm = 400", "Kıvrım"),
        ('kind = "plain"', 'kind = "cable"', "body.structure"),
    ],
)
def test_wrong_settings_give_one_clear_message(
    workplace: Path, capsys: pytest.CaptureFixture[str], old: str, new: str, expected: str
) -> None:
    path = change(workplace, "plain.toml", old, new)

    assert main([path]) == 1

    captured = capsys.readouterr()
    assert expected in captured.err
    assert "Traceback" not in captured.err
    assert not (workplace / "output").exists()


def test_all_wrong_settings_are_listed_at_once(
    workplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    change(workplace, "plain.toml", "layers = 2", "")
    path = change(workplace, "plain.toml", "turn_up_mm", "turnup_mm")

    assert main([path]) == 1

    printed = capsys.readouterr().err
    assert "layers: bu ayar eksik" in printed
    assert "turnup_mm: böyle bir ayar yok" in printed


def test_missing_files_are_named(workplace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["nowhere.toml"]) == 1
    assert "nowhere.toml" in capsys.readouterr().err

    (workplace / "settings/motif.png").unlink()
    assert main(["settings/motif.toml"]) == 1
    assert "motif.png" in capsys.readouterr().err


def test_unusable_image(workplace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (workplace / "settings/motif.png").write_bytes(b"not an image")

    assert main(["settings/motif.toml"]) == 1
    assert "motif.png" in capsys.readouterr().err


def test_settings_file_with_wrong_encoding(
    workplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (workplace / "settings/plain.toml").write_bytes("title = 'Düz'".encode("cp1254"))

    assert main(["settings/plain.toml"]) == 1
    assert "UTF-8" in capsys.readouterr().err


def test_pattern_with_errors_is_not_written(
    workplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = change(workplace, "motif.toml", "max_colors_per_row = 3", "max_colors_per_row = 1")

    assert main([path]) == 1

    assert "Bazı sıralarda sınırdan fazla renk var." in capsys.readouterr().err
    assert not (workplace / "output" / "motif").exists()


def test_runs_from_the_repository_without_installing(workplace: Path) -> None:
    done = subprocess.run(
        [sys.executable, str(ROOT / "knitova.py"), "settings/plain.toml"],
        capture_output=True,
        check=True,
    )

    assert "Gövde" in done.stdout.decode("utf-8")


TRIAL = ["--machine-trial", "12", "3", "1", "10"]


def test_machine_trial_files_are_marked_as_untested(
    workplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["settings/plain.toml", *TRIAL]) == 0

    folder = workplace / "output" / "plain-machine-trial"
    assert {path.name for path in folder.iterdir()} == {"TRIAL_PLAIN.000", "TRIAL_PLAIN.DOT"}
    written = (folder / "TRIAL_PLAIN.000").read_bytes().decode("ascii")
    assert "WIDTH=160\nCOURSES=360\n" in written and "\r" not in written
    assert "DENEME DOSYASI" in capsys.readouterr().out
    assert main(["settings/plain.toml", *TRIAL]) == 1
    assert main(["settings/plain.toml", *TRIAL, "--overwrite"]) == 0


def test_no_machine_trial_without_asking(workplace: Path) -> None:
    assert main(["settings/plain.toml"]) == 0
    assert [path.name for path in (workplace / "output").iterdir()] == ["plain"]


def test_refused_machine_trial_writes_nothing(
    workplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["settings/motif.toml", *TRIAL]) == 1
    assert "jakar" in capsys.readouterr().err
    assert not (workplace / "output").exists()


def test_unusable_machine_values(workplace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["settings/plain.toml", "--machine-trial", "12", "0", "1", "10"]) == 1
    assert "carrier" in capsys.readouterr().err
    assert not (workplace / "output").exists()
