"""Calculate a design with the engines. Nothing is stored."""

import base64
import binascii
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Literal
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from fastapi import APIRouter, Response
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict, Field

from handoff.content import build_content, height_mm
from handoff.grid_image import section_png
from handoff.package import write_package
from handoff.texts import TEXTS, Language
from knit_engine.pattern import BeaniePattern
from knit_engine.section import SectionKind
from knit_engine.sizing import length_mm
from knit_engine.validation import Severity, validate_pattern
from pipeline.build import BuildResult, build_beanie
from pipeline.settings import BeanieSettings
from pipeline.texts import Problem, SettingsError
from vision_engine.image_input import ImageInputError, load_image

router = APIRouter(prefix="/api/v1/designs", tags=["designs"])

_MAX_MOTIF_BASE64 = 7_000_000  # About 5 MB of image data; a protective limit.


class DesignRequest(BaseModel):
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


class DifferenceView(BaseModel):
    kind: SectionKind
    width_mm: float | None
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
    problems: list[ProblemView]
    not_checked: list[str]
    can_export: bool


@router.post("/preview")
def preview(request: DesignRequest) -> DesignPreview:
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
            ColorView(name=color.name, display_hex=color.display_hex)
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


@router.post("/package", response_class=Response)
def package(request: DesignRequest) -> Response:
    """Return the handoff package as one zip file."""
    settings, result = _build(request)
    buffer = BytesIO()
    with TemporaryDirectory() as temporary:
        folder = Path(temporary) / "package"
        write_package(result.pattern, settings.limits, folder, settings.title, request.language)
        with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
            for path in sorted(folder.iterdir()):
                archive.write(path, path.name)
    return Response(
        buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="knitova-package.zip"'},
    )


def _build(request: DesignRequest) -> tuple[BeanieSettings, BuildResult]:
    settings = BeanieSettings.model_validate(request.settings)
    return settings, build_beanie(settings, _motif(settings, request), request.language)


def _motif(settings: BeanieSettings, request: DesignRequest) -> NDArray[np.uint8] | None:
    if not settings.motif:
        return None
    try:
        data = base64.b64decode(request.motif_base64 or "", validate=True)
        return load_image(data).pixels
    except (binascii.Error, ImageInputError) as error:
        raise SettingsError(Problem.IMAGE_UNUSABLE, path=settings.motif.image) from error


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
