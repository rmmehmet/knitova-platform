"""Calculate a design with the engines."""

import base64
import binascii
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Literal
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict, Field

from handoff.content import build_content, height_mm
from handoff.grid_image import section_png
from handoff.package import ExportBlockedError, write_package
from handoff.texts import TEXTS, Language
from knit_engine.pattern import BeaniePattern
from knit_engine.section import SectionKind
from knit_engine.sizing import length_mm
from knit_engine.validation import Severity, validate_pattern
from machine_engine.shima_trial import TrialSettings, program_name, trial_files
from pipeline.build import BuildResult, build_beanie
from pipeline.settings import BeanieSettings
from pipeline.texts import COMMAND_TEXTS, Problem, SettingsError
from vision_engine.image_input import ImageInputError, load_image

_MAX_MOTIF_BASE64 = 7_000_000  # About 5 MB of image data; a protective limit.


class DesignInput(BaseModel):
    """Settings of one beanie. They are checked separately for readable messages."""

    model_config = ConfigDict(extra="forbid")

    settings: dict[str, Any]
    motif_base64: str | None = Field(default=None, max_length=_MAX_MOTIF_BASE64)
    language: Language = Language.EN


class SectionView(BaseModel):
    kind: SectionKind
    stitches: int
    rows: int
    width_mm: float
    height_mm: float
    png_base64: str


class LineView(BaseModel):
    """A line across the open fabric, measured from its start."""

    kind: Literal["bottom_edge", "turn_up"]
    height_mm: float


class FactView(BaseModel):
    label: str
    value: str


class ProblemView(BaseModel):
    severity: Severity
    heading: str
    advice: str
    locations: str


class ColorView(BaseModel):
    name: str
    display_hex: str
    yarn_reference: str | None


class DifferenceView(BaseModel):
    kind: SectionKind
    width_mm: float | None
    height_mm: float


class MotifView(BaseModel):
    """One motif for the editor, written like `motif.grid` in the settings.

    `yarns` has the position in `motif.yarns` for each colour.
    """

    colors: list[str]
    rows: list[str]
    image_rows: int
    yarns: list[int | None]
    width_mm: float
    height_mm: float


class DesignPreview(BaseModel):
    """Everything the design screen shows. Sections are in knitting order."""

    sections: list[SectionView]
    lines: list[LineView]
    colors: list[ColorView]
    facts: list[FactView]
    differences: list[DifferenceView]
    leftover_stitches: int
    leftover_rows: int
    motif: MotifView | None
    problems: list[ProblemView]
    not_checked: list[str]
    can_export: bool


def calculate_preview(request: DesignInput) -> DesignPreview:
    settings, result = _build(request)
    pattern = result.pattern
    report = validate_pattern(pattern, settings.limits)
    content = build_content(pattern, report, TEXTS[request.language])
    return DesignPreview(
        sections=[
            SectionView(
                kind=section.kind,
                stitches=section.stitches,
                rows=section.rows,
                width_mm=float(length_mm(section.stitches, section.gauge.wales_per_10cm)),
                height_mm=float(length_mm(section.rows, section.gauge.courses_per_10cm)),
                png_base64=base64.b64encode(section_png(section, pattern.palette)).decode(),
            )
            for section in pattern.sections
        ],
        lines=_lines(pattern),
        colors=[
            ColorView(
                name=color.name,
                display_hex=color.display_hex,
                yarn_reference=color.yarn_reference,
            )
            for color in pattern.palette.colors
        ],
        facts=[FactView(label=label, value=value) for label, value in content.facts],
        differences=[
            DifferenceView(
                kind=size.kind,
                width_mm=None
                if size.width_difference_mm is None
                else float(size.width_difference_mm),
                height_mm=float(size.height_difference_mm),
            )
            for size in result.sizes
        ],
        leftover_stitches=result.leftover_stitches,
        leftover_rows=result.leftover_rows,
        motif=_motif_view(result, settings),
        problems=[
            ProblemView(
                severity=message.severity,
                heading=problem.heading,
                advice=problem.advice,
                locations=problem.locations,
            )
            for message, problem in zip(report.messages, content.problems, strict=True)
        ],
        not_checked=list(content.not_checked),
        can_export=report.can_export,
    )


def zip_package(request: DesignInput) -> bytes:
    """Return the handoff package as one zip file."""
    settings, result = _build(request)
    buffer = BytesIO()
    with TemporaryDirectory() as temporary:
        folder = Path(temporary) / "package"
        write_package(result.pattern, settings.limits, folder, settings.title, request.language)
        with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
            for path in sorted(folder.iterdir()):
                archive.write(path, path.name)
    return buffer.getvalue()


def zip_machine_trial(
    request: DesignInput, *, gauge: int, carrier: int, speed: int, stitch_length: int
) -> bytes:
    """Return untested machine files as one zip file, with a warning beside them."""
    settings, result = _build(request)
    report = validate_pattern(result.pattern, settings.limits)
    if not report.can_export:
        raise ExportBlockedError(report)
    trial = TrialSettings(
        program=program_name(settings.title),
        gauge=gauge,
        carrier=carrier,
        speed=speed,
        stitch_length=stitch_length,
    )
    files = trial_files(result.pattern, trial).by_name()
    warning = COMMAND_TEXTS[request.language].trial_warning
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("NOT-TESTED.txt", warning + "\n")
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def check(request: DesignInput) -> bytes | None:
    """Refuse a design that cannot be calculated. Return the image data of its motif."""
    settings, _ = _build(request)
    return base64.b64decode(request.motif_base64 or "") if settings.motif else None


def _build(request: DesignInput) -> tuple[BeanieSettings, BuildResult]:
    settings = BeanieSettings.model_validate(request.settings)
    return settings, build_beanie(settings, _motif(settings, request), request.language)


def _motif(settings: BeanieSettings, request: DesignInput) -> NDArray[np.uint8] | None:
    if not settings.motif:
        return None
    try:
        data = base64.b64decode(request.motif_base64 or "", validate=True)
        return load_image(data).pixels
    except (binascii.Error, ImageInputError) as error:
        raise SettingsError(Problem.IMAGE_UNUSABLE, path=settings.motif.image) from error


def _motif_view(result: BuildResult, settings: BeanieSettings) -> MotifView | None:
    if not result.motif:
        return None
    grid, gauge = result.motif.grid, settings.body.gauge
    return MotifView(
        colors=list(grid.colors_hex),
        rows=["".join(f"{cell:x}" for cell in row) for row in grid.cells],
        image_rows=result.motif.image_rows,
        yarns=list(result.motif.yarns),
        width_mm=float(length_mm(len(grid.cells[0]), gauge.wales_per_10cm)),
        height_mm=float(length_mm(len(grid.cells), gauge.courses_per_10cm)),
    )


def _lines(pattern: BeaniePattern) -> list[LineView]:
    edge, turn_up = pattern.inner_layer_rows, pattern.turn_up_rows
    lines: list[tuple[Literal["bottom_edge", "turn_up"], int]] = []
    if pattern.is_double_layer:
        lines.append(("bottom_edge", edge))
    if turn_up:
        lines.append(("turn_up", edge + turn_up))
    if turn_up and pattern.is_double_layer:
        lines.append(("turn_up", edge - turn_up))
    return [LineView(kind=kind, height_mm=float(height_mm(pattern, 0, row))) for kind, row in lines]
