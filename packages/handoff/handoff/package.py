"""Write the complete handoff package to a folder."""

import re
import shutil
from pathlib import Path
from uuid import uuid4

from handoff.grid_image import section_png
from handoff.preview import preview_html
from handoff.technical_sheet import technical_sheet_pdf
from handoff.texts import Language
from knit_engine.pattern import BeaniePattern
from knit_engine.validation import ValidationLimits, ValidationReport, validate_pattern

_SECTION_IMAGE = re.compile(r"\d{2,}-(cuff|body|crown)\.png")


class ExportBlockedError(Exception):
    """The pattern has errors, so no package was written."""

    def __init__(self, report: ValidationReport) -> None:
        super().__init__("The pattern has errors that must be fixed before export.")
        self.report = report


def write_package(
    pattern: BeaniePattern,
    limits: ValidationLimits,
    folder: Path,
    title: str,
    language: Language = Language.TR,
    overwrite: bool = False,
) -> ValidationReport:
    """Check the pattern and write its package. Other files in the folder stay.

    Raises:
        ExportBlockedError: If the checks find an error.
        FileExistsError: If the folder exists and overwrite is not set.
    """
    if folder.exists() and not (overwrite and folder.is_dir()):
        raise FileExistsError(f"{folder} already exists.")
    report = validate_pattern(pattern, limits)
    if not report.can_export:
        raise ExportBlockedError(report)

    files = {
        f"{number:02d}-{section.kind}.png": section_png(section, pattern.palette)
        for number, section in enumerate(pattern.sections, start=1)
    }
    files["design.json"] = pattern.model_dump_json().encode("utf-8")
    files["technical-sheet.pdf"] = technical_sheet_pdf(pattern, report, title, language)
    files["preview.html"] = preview_html(pattern, report, title, language).encode("utf-8")

    # Write beside the target first, so a failure never leaves half a package.
    temporary = folder.with_name(f".{folder.name}-{uuid4().hex}")
    temporary.mkdir()
    try:
        for name, data in files.items():
            _write_file(temporary / name, data)
        if folder.exists():
            _replace_files(temporary, folder)
        else:
            temporary.rename(folder)
    finally:
        shutil.rmtree(temporary, ignore_errors=True)
    return report


def _write_file(path: Path, data: bytes) -> None:
    path.write_bytes(data)


def _replace_files(source: Path, target: Path) -> None:
    for old in target.iterdir():
        if _SECTION_IMAGE.fullmatch(old.name):
            old.unlink()
    for new in source.iterdir():
        new.replace(target / new.name)
