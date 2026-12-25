"""One part of a beanie and the colour of each of its stitches."""

from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from knit_engine.gauge import Gauge
from knit_engine.structure import Structure

_ColorIndex = Annotated[int, Field(ge=0)]
_Row = Annotated[tuple[_ColorIndex, ...], Field(min_length=1)]
_Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class SectionKind(StrEnum):
    """Parts of a beanie, in knitting order."""

    CUFF = "cuff"
    BODY = "body"
    CROWN = "crown"


class Shaping(BaseModel):
    """A stated change in width from the previous section."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    stitch_change: int
    description: _Text

    @field_validator("stitch_change")
    @classmethod
    def _changes_the_width(cls, value: int) -> int:
        if value == 0:
            raise ValueError("Shaping must change the number of stitches.")
        return value


class Section(BaseModel):
    """A rectangular stitch grid.

    Row 0 is the first row knitted. Column 0 is the left edge seen from the
    technical face. Each cell is a position in the pattern's palette.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: SectionKind
    structure: Structure
    gauge: Gauge
    cells: tuple[_Row, ...] = Field(min_length=1)
    shaping_from_previous: Shaping | None = None

    @field_validator("cells")
    @classmethod
    def _rows_have_equal_length(cls, cells: tuple[_Row, ...]) -> tuple[_Row, ...]:
        expected = len(cells[0])
        for index, row in enumerate(cells):
            if len(row) != expected:
                raise ValueError(f"Row {index} has {len(row)} stitches, expected {expected}.")
        return cells

    @property
    def stitches(self) -> int:
        return len(self.cells[0])

    @property
    def rows(self) -> int:
        return len(self.cells)

    def display_rows(self) -> tuple[tuple[int, ...], ...]:
        """Rows from top to bottom as shown on screen: last knitted row first."""
        return self.cells[::-1]
