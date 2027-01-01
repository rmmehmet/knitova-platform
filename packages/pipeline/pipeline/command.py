"""The command-line tool: one settings file in, one handoff package out."""

import argparse
import re
import sys
import tomllib
from collections.abc import Iterator, Sequence
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray
from pydantic import ValidationError

from handoff.content import build_content
from handoff.package import ExportBlockedError, write_package
from handoff.texts import TEXTS, Language
from knit_engine.pattern import BeaniePattern
from knit_engine.validation import ValidationReport
from machine_engine.shima_trial import (
    TrialFiles,
    TrialSettings,
    UnsupportedPatternError,
    trial_files,
)
from pipeline.build import BuildResult, SectionSize, build_beanie
from pipeline.problems import setting_problems
from pipeline.settings import BeanieSettings
from pipeline.texts import COMMAND_TEXTS, Problem, SettingsError
from vision_engine.image_input import ImageInputError, load_image


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the command. Return 0 on success, 1 on a problem the user can fix."""
    options = _parser().parse_args(arguments)
    language = Language(options.language)
    texts = COMMAND_TEXTS[language]
    folder = options.output or Path("output") / options.settings.stem
    trial_folder = folder.with_name(f"{folder.name}-machine-trial")
    try:
        settings = _read_settings(options.settings)
        result = build_beanie(settings, _read_motif(settings, options.settings), language)
        trial = _trial(result.pattern, options.machine_trial, options.settings.stem)
        if trial and trial_folder.exists() and not options.overwrite:
            raise SettingsError(Problem.OUTPUT_EXISTS, folder=trial_folder)
        report = _write(result.pattern, settings, folder, language, options.overwrite)
        if trial:
            _write_trial(trial, trial_folder)
    except SettingsError as error:
        return _fail(error.text(language))
    except UnsupportedPatternError as error:
        return _fail(texts.trial_refused.format(reason=texts.trial_reasons[error.reason]))
    except ValidationError as error:
        return _fail(texts.wrong_settings, *setting_problems(error, language))
    except ExportBlockedError as error:
        return _fail(texts.not_written, *_problems(result.pattern, error.report, language))

    print(settings.title)
    for line in _sizes(result, language):
        print(line)
    for line in _problems(result.pattern, report, language):
        print(line)
    print(texts.written.format(folder=folder))
    if trial:
        print(texts.written.format(folder=trial_folder))
        print(texts.trial_warning)
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="knitova", description="Ayar dosyasından teknisyen paketi üretir."
    )
    parser.add_argument("settings", type=Path, help="ayar dosyası (.toml)")
    parser.add_argument("--output", type=Path, help="paketin klasörü (output/<dosya adı>)")
    parser.add_argument("--overwrite", action="store_true", help="var olan paketi değiştir")
    parser.add_argument("--language", choices=[*Language], default=Language.TR, help="dil")
    parser.add_argument(
        "--machine-trial",
        nargs=4,
        type=int,
        metavar=("INCELIK", "MEKIK", "HIZ", "ILMEK_AYARI"),
        help="KnitPaint için denenmemiş .000 ve .DOT dosyaları da yaz",
    )
    return parser


def _fail(*lines: str) -> int:
    for line in lines:
        print(line, file=sys.stderr)
    return 1


def _read(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        raise SettingsError(Problem.FILE_UNREADABLE, path=path) from error


def _read_settings(path: Path) -> BeanieSettings:
    try:
        # Some Windows editors start the file with an invisible mark.
        text = _read(path).decode("utf-8-sig")
        data: dict[str, Any] = tomllib.loads(text, parse_float=Decimal)
    except UnicodeDecodeError as error:
        raise SettingsError(Problem.NOT_UTF8, path=path) from error
    except tomllib.TOMLDecodeError as error:
        raise SettingsError(Problem.NOT_TOML, path=path, detail=error) from error
    return BeanieSettings.model_validate(data)


def _read_motif(settings: BeanieSettings, settings_path: Path) -> NDArray[np.uint8] | None:
    if not settings.motif:
        return None
    path = settings_path.parent / settings.motif.image
    try:
        return load_image(_read(path)).pixels
    except ImageInputError as error:
        raise SettingsError(Problem.IMAGE_UNUSABLE, path=path) from error


def _write(
    pattern: BeaniePattern,
    settings: BeanieSettings,
    folder: Path,
    language: Language,
    overwrite: bool,
) -> ValidationReport:
    try:
        folder.parent.mkdir(parents=True, exist_ok=True)
        return write_package(pattern, settings.limits, folder, settings.title, language, overwrite)
    except FileExistsError as error:
        raise SettingsError(Problem.OUTPUT_EXISTS, folder=folder) from error
    except OSError as error:
        raise SettingsError(Problem.OUTPUT_FAILED, folder=folder, detail=error.strerror) from error


def _trial(pattern: BeaniePattern, values: list[int] | None, name: str) -> TrialFiles | None:
    if values is None:
        return None
    gauge, carrier, speed, stitch_length = values
    settings = TrialSettings(
        program=_program(name),
        gauge=gauge,
        carrier=carrier,
        speed=speed,
        stitch_length=stitch_length,
    )
    return trial_files(pattern, settings)


def _program(name: str) -> str:
    return "TRIAL_" + re.sub(r"[^A-Z0-9]+", "_", name.upper())[:30]


def _write_trial(files: TrialFiles, folder: Path) -> None:
    name = files.program
    try:
        folder.mkdir(exist_ok=True)
        (folder / f"{name}.000").write_bytes(files.knit_data.encode("ascii"))
        (folder / f"{name}.DOT").write_bytes(files.dot_pattern.encode("ascii"))
    except OSError as error:
        raise SettingsError(Problem.OUTPUT_FAILED, folder=folder, detail=error.strerror) from error


def _sizes(result: BuildResult, language: Language) -> Iterator[str]:
    texts = COMMAND_TEXTS[language]
    for size in result.sizes:
        yield texts.size.format(
            section=TEXTS[language].section_names[size.kind],
            stitches=size.stitches,
            rows=size.rows,
            width=_tenths(size.width_mm, language),
            height=_tenths(size.height_mm, language),
        )
        yield _difference(size, language)
    if result.leftover_stitches or result.leftover_rows:
        yield texts.leftover.format(stitches=result.leftover_stitches, rows=result.leftover_rows)


def _difference(size: SectionSize, language: Language) -> str:
    texts = COMMAND_TEXTS[language]
    height = _tenths(size.height_difference_mm, language, sign="+")
    if size.width_difference_mm is None:
        return texts.height_difference.format(height=height)
    width = _tenths(size.width_difference_mm, language, sign="+")
    return texts.difference.format(width=width, height=height)


def _tenths(value: Decimal, language: Language, sign: str = "") -> str:
    rounded = value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP) + 0  # Never "-0.0".
    return f"{rounded:{sign}}".replace(".", TEXTS[language].decimal_mark)


def _problems(
    pattern: BeaniePattern, report: ValidationReport, language: Language
) -> Iterator[str]:
    texts = TEXTS[language]
    content = build_content(pattern, report, texts)
    for problem in content.problems:
        yield f"{problem.heading} {problem.advice}"
        if problem.locations:
            yield f"  {problem.locations}"
    yield f"{texts.not_checked}: {', '.join(content.not_checked)}. {texts.not_checked_note}"
