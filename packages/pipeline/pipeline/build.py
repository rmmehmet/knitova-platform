"""Turn settings into a beanie pattern."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

import numpy as np
from numpy.typing import NDArray

from handoff.texts import Language
from knit_engine.artwork import ArtworkGrid, artwork_to_grid, match_colors, rows_for_artwork
from knit_engine.errors import DimensionError
from knit_engine.gauge import Gauge
from knit_engine.palette import Palette, YarnColor
from knit_engine.pattern import BeaniePattern, Construction
from knit_engine.placement import PlacedMotif, place_motif
from knit_engine.section import Section, SectionKind
from knit_engine.sizing import (
    PanelRequest,
    PanelSize,
    calculate_panel_size,
    length_mm,
    round_half_up,
)
from pipeline.settings import BeanieSettings, MotifGrid, MotifSettings
from pipeline.texts import COMMAND_TEXTS, Problem, SettingsError

# A protective limit against typing errors, not a technical fact.
MAX_CELLS = 2_000_000


@dataclass(frozen=True)
class SectionSize:
    """Calculated size of a section whose size was requested.

    The width difference is None for a cuff: its stitch count follows the body.
    """

    kind: SectionKind
    stitches: int
    rows: int
    width_mm: Decimal
    height_mm: Decimal
    width_difference_mm: Decimal | None
    height_difference_mm: Decimal


@dataclass(frozen=True)
class MotifResult:
    """One motif, and the rows that the proportions of its image need.

    `yarns` has the position of the stated yarn for each colour, or None.
    """

    grid: ArtworkGrid
    image_rows: int
    yarns: tuple[int | None, ...]


@dataclass(frozen=True)
class BuildResult:
    """The pattern, and what differs from the request."""

    pattern: BeaniePattern
    sizes: tuple[SectionSize, ...]
    leftover_stitches: int
    leftover_rows: int
    motif: MotifResult | None = None


def build_beanie(
    settings: BeanieSettings,
    pixels: NDArray[np.uint8] | None = None,
    language: Language = Language.TR,
) -> BuildResult:
    """Build a pattern. The motif's pixels are needed when settings have a motif.

    Raises:
        SettingsError: If the settings do not fit together.
    """
    _check_combinations(settings)
    body = _body_size(settings)
    cuff = _cuff_size(settings, body.stitches)
    sizes = (cuff, body) if cuff else (body,)
    _check_cell_count(settings, sizes)

    motif = None
    if settings.motif:
        if pixels is None:
            raise ValueError("The pixels of the motif are missing.")
        motif = _motif(settings.motif, settings.body.gauge, pixels)
        placed = _place(settings.motif, motif.grid, body)
        palette = _palette(settings.motif, motif, language)
    else:
        palette = Palette(colors=settings.colors)
        color = _color_index("body", settings.body.color or 1, palette)
        placed = PlacedMotif(_one_color(color, body.stitches, body.rows), 0, 0)

    inner_rows = body.rows // 2 if settings.layers == 2 else 0
    sections = tuple(_sections(settings, cuff, placed, palette))
    pattern = BeaniePattern(
        construction=settings.construction,
        seam_stitches_per_side=settings.seam_stitches_per_side,
        palette=palette,
        sections=sections,
        inner_layer_rows=inner_rows,
        turn_up_rows=_turn_up_rows(settings.turn_up_mm, sections, inner_rows),
        crown_closing=settings.crown_closing,
    )
    return BuildResult(pattern, sizes, placed.leftover_stitches, placed.leftover_rows, motif)


def _check_combinations(settings: BeanieSettings) -> None:
    if settings.construction is Construction.SEAMLESS and settings.seam_stitches_per_side:
        raise SettingsError(Problem.SEAMLESS_WITH_SEAM)
    if settings.layers == 2 and (settings.cuff or settings.crown):
        raise SettingsError(Problem.LAYERS_WITH_PARTS)
    if bool(settings.colors) == bool(settings.motif):
        raise SettingsError(Problem.COLORS_OR_MOTIF)
    if settings.motif and settings.body.color is not None:
        raise SettingsError(Problem.BODY_COLOR_WITH_MOTIF)
    names = {color.name.casefold() for color in settings.colors}
    if len(names) != len(settings.colors):
        raise SettingsError(Problem.DUPLICATE_COLOR)


def _body_size(settings: BeanieSettings) -> SectionSize:
    size = _panel_size(
        "width_mm / body.height_mm",
        PanelRequest(
            width_mm=settings.width_mm,
            height_mm=settings.body.height_mm,
            stitch_multiple=settings.stitch_multiple,
            row_multiple=settings.layers,  # Two layers need the same number of rows.
        ),
        settings.body.gauge,
    )
    return SectionSize(
        SectionKind.BODY,
        size.stitches,
        size.rows,
        size.width_mm,
        size.height_mm,
        size.width_difference_mm,
        size.height_difference_mm,
    )


def _cuff_size(settings: BeanieSettings, stitches: int) -> SectionSize | None:
    if not settings.cuff:
        return None
    gauge = settings.cuff.gauge
    request = PanelRequest(width_mm=settings.width_mm, height_mm=settings.cuff.height_mm)
    size = _panel_size("cuff.height_mm", request, gauge)
    return SectionSize(
        SectionKind.CUFF,
        stitches,
        size.rows,
        length_mm(stitches, gauge.wales_per_10cm),
        size.height_mm,
        None,
        size.height_difference_mm,
    )


def _panel_size(name: str, request: PanelRequest, gauge: Gauge) -> PanelSize:
    try:
        return calculate_panel_size(request, gauge)
    except DimensionError as error:
        raise SettingsError(Problem.TOO_SMALL, name=name) from error


def _check_cell_count(settings: BeanieSettings, sizes: Iterable[SectionSize]) -> None:
    """Check the crown's widths and the size of all sections before building them."""
    cells = 0
    stitches = 0
    for size in sizes:
        stitches = size.stitches
        cells += size.stitches * size.rows
    for step, crown in enumerate(settings.crown, start=1):
        stitches += crown.shaping.stitch_change if crown.shaping else 0
        if stitches < 1:
            raise SettingsError(Problem.CROWN_TOO_NARROW, step=step, stitches=stitches)
        cells += stitches * crown.rows
    if cells > MAX_CELLS:
        raise SettingsError(Problem.TOO_LARGE, cells=cells, limit=MAX_CELLS)


def _motif(motif: MotifSettings, gauge: Gauge, pixels: NDArray[np.uint8]) -> MotifResult:
    height, width = pixels.shape[:2]
    try:
        rows = rows_for_artwork(width, height, motif.stitches, gauge)
    except DimensionError as error:
        raise SettingsError(Problem.TOO_SMALL, name="motif.stitches") from error
    if motif.stitches * rows > MAX_CELLS:
        raise SettingsError(Problem.TOO_LARGE, cells=motif.stitches * rows, limit=MAX_CELLS)
    if motif.grid:
        grid = _corrected(motif.grid, motif.stitches)
    else:
        grid = artwork_to_grid(pixels, motif.stitches, rows, motif.max_colors)
    return MotifResult(grid, rows, _yarns(motif, grid))


def _yarns(motif: MotifSettings, grid: ArtworkGrid) -> tuple[int | None, ...]:
    found = match_colors([yarn.color for yarn in motif.yarns], grid.colors_hex)
    if None in found or len(set(found)) != len(found):
        raise SettingsError(Problem.YARNS_UNUSABLE)
    return tuple(
        found.index(color) if color in found else None for color in range(len(grid.colors_hex))
    )


def _corrected(grid: MotifGrid, stitches: int) -> ArtworkGrid:
    numbers = {f"{number:x}": number for number in range(len(grid.colors))}
    if any(len(row) != stitches or not numbers.keys() >= set(row) for row in grid.rows):
        last = f"{len(grid.colors) - 1:x}"
        raise SettingsError(Problem.GRID_UNUSABLE, stitches=stitches, last=last)
    if stitches * len(grid.rows) > MAX_CELLS:
        raise SettingsError(Problem.TOO_LARGE, cells=stitches * len(grid.rows), limit=MAX_CELLS)
    return ArtworkGrid(
        tuple(tuple(numbers[cell] for cell in row) for row in grid.rows), grid.colors
    )


def _place(motif: MotifSettings, grid: ArtworkGrid, body: SectionSize) -> PlacedMotif:
    try:
        return place_motif(grid.cells, body.stitches, body.rows, motif.placement)
    except DimensionError as error:
        raise SettingsError(Problem.MOTIF_TOO_LARGE) from error


def _palette(motif: MotifSettings, result: MotifResult, language: Language) -> Palette:
    yarns = [None if index is None else motif.yarns[index] for index in result.yarns]

    def names(language: Language) -> list[str]:
        default = COMMAND_TEXTS[language].color_name
        return [
            yarn.name if yarn and yarn.name else default.format(number=number)
            for number, yarn in enumerate(yarns, start=1)
        ]

    # Settings that work in one language must work in the other.
    for each in Language:
        used: set[str] = set()
        for name in names(each):
            if name.casefold() in used:
                raise SettingsError(Problem.DUPLICATE_YARN, name=name)
            used.add(name.casefold())

    return Palette(
        colors=tuple(
            YarnColor(
                name=name,
                display_hex=yarn.display_hex if yarn and yarn.display_hex else color,
                yarn_reference=yarn.yarn_reference if yarn else None,
            )
            for name, yarn, color in zip(
                names(language), yarns, result.grid.colors_hex, strict=True
            )
        )
    )


def _sections(
    settings: BeanieSettings, cuff_size: SectionSize | None, placed: PlacedMotif, palette: Palette
) -> Iterable[Section]:
    stitches = len(placed.cells[0])
    if settings.cuff and cuff_size:
        color = _color_index("cuff", settings.cuff.color, palette)
        yield Section(
            kind=SectionKind.CUFF,
            structure=settings.cuff.structure,
            gauge=settings.cuff.gauge,
            cells=_one_color(color, stitches, cuff_size.rows),
        )
    body = settings.body
    yield Section(
        kind=SectionKind.BODY, structure=body.structure, gauge=body.gauge, cells=placed.cells
    )
    for crown in settings.crown:
        stitches += crown.shaping.stitch_change if crown.shaping else 0
        color = _color_index("crown", crown.color, palette)
        yield Section(
            kind=SectionKind.CROWN,
            structure=crown.structure,
            gauge=body.gauge,
            cells=_one_color(color, stitches, crown.rows),
            shaping_from_previous=crown.shaping,
        )


def _one_color(color: int, stitches: int, rows: int) -> tuple[tuple[int, ...], ...]:
    return ((color,) * stitches,) * rows


def _color_index(section: str, number: int, palette: Palette) -> int:
    available = len(palette.colors)
    if number > available:
        raise SettingsError(
            Problem.COLOR_MISSING, section=section, number=number, available=available
        )
    return number - 1


def _turn_up_rows(height_mm: Decimal, sections: tuple[Section, ...], inner_rows: int) -> int:
    """Count the rows from the bottom edge, using the gauge of each section."""
    if not height_mm:
        return 0
    total = sum(section.rows for section in sections)
    rows, remaining = 0, height_mm
    for section in sections:
        needed = round_half_up(remaining * section.gauge.courses_per_10cm / 100)
        if needed <= section.rows or section is sections[-1]:
            rows += needed
            break
        rows += section.rows
        remaining -= length_mm(section.rows, section.gauge.courses_per_10cm)
    if rows == 0:
        raise SettingsError(Problem.TOO_SMALL, name="turn_up_mm")
    available = total - inner_rows
    if rows >= available:
        raise SettingsError(Problem.TURN_UP_TOO_LONG, rows=rows, available=available)
    return rows
