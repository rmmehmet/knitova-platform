"""Place a motif in a section."""

from dataclasses import dataclass
from enum import StrEnum

from knit_engine.errors import DimensionError

_Cells = tuple[tuple[int, ...], ...]


class Placement(StrEnum):
    """How a motif fills a section."""

    CENTERED = "centered"
    REPEATED = "repeated"


@dataclass(frozen=True)
class PlacedMotif:
    """Section cells, and the size of any repeat cut off at the far edges."""

    cells: _Cells
    leftover_stitches: int
    leftover_rows: int


def place_motif(
    motif: _Cells, stitches: int, rows: int, placement: Placement, background: int = 0
) -> PlacedMotif:
    """Fill a section of the given size with a motif.

    Repeats start at row 0, stitch 0. A centred motif is surrounded by the
    background colour; uneven space goes to the right and above.

    Raises:
        DimensionError: If a centred motif is larger than the section.
    """
    if stitches < 1 or rows < 1:
        raise ValueError("The section must be at least 1 stitch by 1 row.")
    if not motif or not motif[0] or any(len(row) != len(motif[0]) for row in motif):
        raise ValueError("The motif must be rectangular and not empty.")

    width, height = len(motif[0]), len(motif)
    if placement is Placement.REPEATED:
        cells = tuple(
            tuple(motif[row % height][stitch % width] for stitch in range(stitches))
            for row in range(rows)
        )
        return PlacedMotif(cells, leftover_stitches=stitches % width, leftover_rows=rows % height)

    if width > stitches or height > rows:
        raise DimensionError(
            f"The motif ({width} x {height}) does not fit in the section ({stitches} x {rows})."
        )
    left = (stitches - width) // 2
    below = (rows - height) // 2
    empty_row = (background,) * stitches
    middle = tuple(
        (background,) * left + row + (background,) * (stitches - width - left) for row in motif
    )
    cells = (empty_row,) * below + middle + (empty_row,) * (rows - height - below)
    return PlacedMotif(cells, leftover_stitches=0, leftover_rows=0)
