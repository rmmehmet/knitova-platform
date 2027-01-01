"""Trial files in the form of two sample files from the product owner.

NOT A VERIFIED MACHINE PROGRAM. The form was copied from one pair of samples,
`.000` and `.DOT`, without a specification. Nothing was opened in KnitPaint or
knitted. What the samples do not show is refused, except for these guesses:

- F1 and B2 are a front and a back stitch; 1 and 2 in the `.DOT` file are the same.
- Two neighbouring front stitches are written F1F1; the samples only alternate.
- Y, S and V repeat CARRIER, STITCH_LEN and SPEED of the header.
- Row 1 is the first row knitted, in both files.
- COURSES counts the rows that are written. In the sample it says 16 above 4 rows.

The samples show no cast-on, waste yarn or bind-off, so these are missing here.
"""

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum
from itertools import batched
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from knit_engine.pattern import BeaniePattern, Construction
from knit_engine.section import Section
from knit_engine.structure import Jacquard, Rib

_FRONT, _BACK = 1, 2
_STITCHES = {_FRONT: "F1", _BACK: "B2"}
_Number = Annotated[int, Field(ge=1, le=999)]


class TrialSettings(BaseModel):
    """Machine values. The user states all of them; there are no defaults."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    program: Annotated[str, StringConstraints(pattern=r"^[A-Z0-9_]{1,40}$")]
    gauge: _Number
    carrier: _Number
    speed: _Number
    stitch_length: _Number


class Unsupported(StrEnum):
    """What the sample files do not show."""

    JACQUARD = "jacquard"
    SEVERAL_COLORS = "several_colors"
    SEAMLESS = "seamless"
    SHAPING = "shaping"
    ODD_WIDTH = "odd_width"


class UnsupportedPatternError(Exception):
    def __init__(self, reason: Unsupported) -> None:
        super().__init__(reason.value)
        self.reason = reason


@dataclass(frozen=True)
class TrialFiles:
    program: str
    knit_data: str
    dot_pattern: str

    def by_name(self) -> dict[str, bytes]:
        return {
            f"{self.program}.000": self.knit_data.encode("ascii"),
            f"{self.program}.DOT": self.dot_pattern.encode("ascii"),
        }


def program_name(title: str) -> str:
    """A name in plain capital letters that says it is a trial."""
    plain = unicodedata.normalize("NFD", title.replace("ı", "i"))
    plain = "".join(letter for letter in plain if not unicodedata.combining(letter)).upper()
    return "TRIAL_" + (re.sub(r"[^A-Z0-9]+", "_", plain)[:30].strip("_") or "DESIGN")


def trial_files(pattern: BeaniePattern, settings: TrialSettings) -> TrialFiles:
    """Write every row of the pattern, with its seam stitches, in both forms."""
    _check(pattern)
    seam = pattern.seam_stitches_per_side
    rows = [row for section in pattern.sections for row in [_row(section, seam)] * section.rows]
    return TrialFiles(
        program=settings.program,
        knit_data=_knit_data(rows, settings),
        dot_pattern=_dot_pattern(rows),
    )


def _check(pattern: BeaniePattern) -> None:
    sections = pattern.sections
    if pattern.construction is Construction.SEAMLESS:
        raise UnsupportedPatternError(Unsupported.SEAMLESS)
    if any(isinstance(section.structure, Jacquard) for section in sections):
        raise UnsupportedPatternError(Unsupported.JACQUARD)
    if len({cell for section in sections for row in section.cells for cell in row}) > 1:
        raise UnsupportedPatternError(Unsupported.SEVERAL_COLORS)
    if len({section.stitches for section in sections}) > 1:
        raise UnsupportedPatternError(Unsupported.SHAPING)
    if sections[0].stitches % 2:  # The samples write stitches in pairs.
        raise UnsupportedPatternError(Unsupported.ODD_WIDTH)


def _row(section: Section, seam: int) -> tuple[int, ...]:
    """Front and back stitches of one row. A rib runs on into the seam."""
    columns = range(-seam, section.stitches + seam)
    rib = section.structure
    if not isinstance(rib, Rib):
        return (_FRONT,) * len(columns)
    return tuple(
        _FRONT if column % (rib.knit + rib.purl) < rib.knit else _BACK for column in columns
    )


def _knit_data(rows: list[tuple[int, ...]], settings: TrialSettings) -> str:
    options = f"Y{settings.carrier} S{settings.stitch_length} V{settings.speed}"
    lines = [
        "[SHIMA_A52_KNIT_DATA]",
        f"PROGRAM={settings.program}",
        f"GAUGE={settings.gauge}G",
        f"WIDTH={len(rows[0])}",
        f"COURSES={len(rows)}",
        f"CARRIER={settings.carrier}",
        f"SPEED={settings.speed}",
        f"STITCH_LEN={settings.stitch_length}",
        "DATA_START",
    ]
    for number, row in enumerate(rows, start=1):
        pairs = ("".join(_STITCHES[stitch] for stitch in pair) for pair in batched(row, 2))
        lines.append(f"C{number:03}: {' '.join(pairs)} | OPT: {options}")
    return "\n".join([*lines, "DATA_END", ""])


def _dot_pattern(rows: list[tuple[int, ...]]) -> str:
    lines = [
        "# SHIMA SEIKI SDS-ONE A52 SAMPLE DOT PATTERN",  # As in the sample file.
        f"# GRID: {len(rows[0])}x{len(rows)}",
        *(" ".join(map(str, row)) for row in rows),
    ]
    return "\n".join([*lines, ""])
