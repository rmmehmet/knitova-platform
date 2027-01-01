"""The command-line tool: one settings file in, one handoff package out."""

import argparse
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
from pipeline.build import BuildResult, SectionSize, build_beanie
from pipeline.settings import BeanieSettings
from pipeline.texts import COMMAND_TEXTS, Problem, SettingsError
from vision_engine.image_input import ImageInputError, load_image


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the command. Return 0 on success, 1 on a problem the user can fix."""
    options = _parser().parse_args(arguments)
    language = Language(options.language)
    texts = COMMAND_TEXTS[language]
    folder = options.output or Path("output") / options.settings.stem
    try:
        settings = _read_settings(options.settings)
        result = build_beanie(settings, _read_motif(settings, options.settings), language)
        report = _write(result.pattern, settings, folder, language, options.overwrite)
    except SettingsError as error:
        return _fail(error.text(language))
    except ValidationError as error:
        return _fail(texts.wrong_settings, *_setting_problems(error, language))
    except ExportBlockedError as error:
        return _fail(texts.not_written, *_problems(result.pattern, error.report, language))

    print(settings.title)
    for line in _sizes(result, language):
        print(line)
    for line in _problems(result.pattern, report, language):
        print(line)
    print(texts.written.format(folder=folder))
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="knitova", description="Ayar dosyasından teknisyen paketi üretir."
    )
    parser.add_argument("settings", type=Path, help="ayar dosyası (.toml)")
    parser.add_argument("--output", type=Path, help="paketin klasörü (output/<dosya adı>)")
    parser.add_argument("--overwrite", action="store_true", help="var olan paketi değiştir")
    parser.add_argument("--language", choices=[*Language], default=Language.TR, help="dil")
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


def _setting_problems(error: ValidationError, language: Language) -> Iterator[str]:
    texts = COMMAND_TEXTS[language]
    for detail in error.errors():
        name = ".".join(str(part) for part in detail["loc"])
        if detail["type"] in ("missing", "union_tag_not_found"):
            yield texts.missing.format(name=name)
        elif detail["type"] == "extra_forbidden":
            yield texts.unknown.format(name=name)
        else:
            line = texts.invalid.format(name=name, value=str(detail["input"])[:60])
            expected = _expected(detail.get("ctx", {}))
            yield f"{line} ({texts.expected.format(expected=expected)})" if expected else line


def _expected(context: dict[str, Any]) -> str:
    signs = {"expected": "", "expected_tags": "", "gt": "> ", "ge": "≥ ", "lt": "< ", "le": "≤ "}
    return ", ".join(f"{sign}{context[key]}" for key, sign in signs.items() if key in context)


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
