"""A complete beanie design, independent of any knitting machine."""

from enum import StrEnum
from itertools import pairwise
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from knit_engine.finishing import CrownClosing
from knit_engine.palette import Palette
from knit_engine.section import Section, SectionKind


class Construction(StrEnum):
    """How the beanie is closed into a tube."""

    FLAT_SEAMED = "flat_seamed"
    SEAMLESS = "seamless"


class BeaniePattern(BaseModel):
    """Sections in knitting order, with the colour of every stitch.

    Seam stitches are counted here and are not part of the section grids.
    The turn-up is the first rows knitted, folded outwards; it is part of the
    grids. A crown closing of None means that it was not stated.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal["0.2"] = "0.2"
    construction: Construction
    seam_stitches_per_side: int = Field(default=0, ge=0)
    palette: Palette
    sections: tuple[Section, ...]
    turn_up_rows: int = Field(default=0, ge=0)
    crown_closing: CrownClosing | None = None

    @property
    def total_rows(self) -> int:
        return sum(section.rows for section in self.sections)

    @model_validator(mode="after")
    def _is_consistent(self) -> Self:
        self._check_seam()
        self._check_section_order()
        self._check_colors()
        self._check_widths()
        self._check_turn_up()
        return self

    def _check_seam(self) -> None:
        if self.construction is Construction.SEAMLESS and self.seam_stitches_per_side:
            raise ValueError("A seamless pattern cannot have seam stitches.")

    def _check_section_order(self) -> None:
        kinds = [section.kind for section in self.sections]
        after_cuff = kinds[1:] if kinds[:1] == [SectionKind.CUFF] else kinds
        has_body_next = after_cuff[:1] == [SectionKind.BODY]
        if not has_body_next or any(kind is not SectionKind.CROWN for kind in after_cuff[1:]):
            raise ValueError(
                "Sections must be in knitting order: an optional cuff, one body, "
                "then any number of crown sections."
            )

    def _check_colors(self) -> None:
        available = len(self.palette.colors)
        for index, section in enumerate(self.sections):
            highest = max(max(row) for row in section.cells)
            if highest >= available:
                raise ValueError(
                    f"Section {index} ({section.kind}) uses colour {highest}, "
                    f"but the palette ends at {available - 1}."
                )

    def _check_widths(self) -> None:
        if self.sections[0].shaping_from_previous is not None:
            raise ValueError("The first section cannot be shaped from a previous one.")
        for index, (previous, current) in enumerate(pairwise(self.sections), start=1):
            shaping = current.shaping_from_previous
            expected = previous.stitches + (shaping.stitch_change if shaping else 0)
            if current.stitches != expected:
                raise ValueError(
                    f"Section {index} ({current.kind}) has {current.stitches} stitches, "
                    f"expected {expected}: the previous section has {previous.stitches}. "
                    "State the change as shaping."
                )

    def _check_turn_up(self) -> None:
        if self.turn_up_rows >= self.total_rows:
            raise ValueError(
                f"The turn-up has {self.turn_up_rows} rows, "
                f"but the whole beanie has only {self.total_rows}."
            )
