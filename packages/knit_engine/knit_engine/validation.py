"""Report what may make a valid pattern hard or impossible to knit."""

from collections.abc import Callable, Iterator
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from knit_engine.gauge import ValueSource
from knit_engine.pattern import BeaniePattern, Construction
from knit_engine.section import Section, SectionKind
from knit_engine.structure import Jacquard, JacquardBack, Rib


class Severity(StrEnum):
    """Errors block export. Warnings appear on the technical sheet."""

    ERROR = "error"
    WARNING = "warning"


class CheckCode(StrEnum):
    """Stable names for the checks."""

    TOO_MANY_COLORS = "TOO_MANY_COLORS"
    COLORS_NEED_JACQUARD = "COLORS_NEED_JACQUARD"
    FLOAT_TOO_LONG = "FLOAT_TOO_LONG"
    ISOLATED_STITCH = "ISOLATED_STITCH"
    RIB_REPEAT = "RIB_REPEAT"
    GAUGE_NOT_CONFIRMED = "GAUGE_NOT_CONFIRMED"
    MACHINE_LIMITS = "MACHINE_LIMITS"


class Location(BaseModel):
    """Stitches in one row of a section, counted from 0, both ends included.

    In a seamless section, last_stitch may be smaller than first_stitch when
    the range crosses the edge.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    row: int
    first_stitch: int
    last_stitch: int


class Message(BaseModel):
    """One problem in one section, with every place it occurs."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    code: CheckCode
    severity: Severity
    section_index: int
    section_kind: SectionKind
    explanation: str
    suggestion: str
    locations: tuple[Location, ...] = ()


class ValidationLimits(BaseModel):
    """Limits chosen by the user. A check without its limit does not run."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    max_colors_per_row: int | None = Field(default=None, ge=1)
    max_float_stitches: int | None = Field(default=None, ge=0)


class ValidationReport(BaseModel):
    """Problems found, and the checks that did not run."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    messages: tuple[Message, ...]
    not_checked: tuple[CheckCode, ...]

    @property
    def can_export(self) -> bool:
        return all(message.severity is not Severity.ERROR for message in self.messages)


def validate_pattern(pattern: BeaniePattern, limits: ValidationLimits) -> ValidationReport:
    """Check a pattern without changing it."""
    wraps = pattern.construction is Construction.SEAMLESS
    messages = tuple(
        message
        for index, section in enumerate(pattern.sections)
        for message in _check_section(index, section, limits, wraps)
    )
    return ValidationReport(messages=messages, not_checked=_not_checked(pattern, limits))


def _not_checked(pattern: BeaniePattern, limits: ValidationLimits) -> tuple[CheckCode, ...]:
    skipped: list[CheckCode] = []
    if limits.max_colors_per_row is None:
        skipped.append(CheckCode.TOO_MANY_COLORS)
    if limits.max_float_stitches is None and any(map(_has_floats, pattern.sections)):
        skipped.append(CheckCode.FLOAT_TOO_LONG)
    skipped.append(CheckCode.MACHINE_LIMITS)  # No verified machine profiles exist yet.
    return tuple(skipped)


def _check_section(
    index: int, section: Section, limits: ValidationLimits, wraps: bool
) -> Iterator[Message]:
    def message(
        code: CheckCode,
        severity: Severity,
        explanation: str,
        suggestion: str,
        locations: tuple[Location, ...] = (),
    ) -> Message:
        return Message(
            code=code,
            severity=severity,
            section_index=index,
            section_kind=section.kind,
            explanation=explanation,
            suggestion=suggestion,
            locations=locations,
        )

    limit = limits.max_colors_per_row
    if limit is not None and (rows := _rows_where(section, lambda colors: colors > limit)):
        yield message(
            CheckCode.TOO_MANY_COLORS,
            Severity.ERROR,
            f"Some rows use more than {limit} colours.",
            "Use fewer colours in these rows, or raise the limit if the machine allows it.",
            rows,
        )

    if not isinstance(section.structure, Jacquard) and (
        rows := _rows_where(section, lambda colors: colors > 1)
    ):
        yield message(
            CheckCode.COLORS_NEED_JACQUARD,
            Severity.ERROR,
            f"Some rows use several colours, but the structure is {section.structure.kind}.",
            "Use one colour in each of these rows, or change the structure to jacquard.",
            rows,
        )

    max_float = limits.max_float_stitches
    if (
        max_float is not None
        and _has_floats(section)
        and (floats := tuple(_long_floats(section, max_float, wraps)))
    ):
        yield message(
            CheckCode.FLOAT_TOO_LONG,
            Severity.WARNING,
            f"Some yarns float behind more than {max_float} stitches.",
            "Add stitches of the missing colour, or use a knitted jacquard back.",
            floats,
        )

    if isolated := tuple(_isolated_stitches(section, wraps)):
        yield message(
            CheckCode.ISOLATED_STITCH,
            Severity.WARNING,
            "Some stitches have no neighbour of the same colour.",
            "Check whether they are part of the design or noise from the image.",
            isolated,
        )

    if isinstance(section.structure, Rib):
        repeat = section.structure.knit + section.structure.purl
        if section.stitches % repeat:
            yield message(
                CheckCode.RIB_REPEAT,
                Severity.WARNING,
                f"{section.stitches} stitches is not a multiple of the {repeat}-stitch rib repeat.",
                f"Use a multiple of {repeat}, unless the extra edge stitches are intended.",
            )

    if section.gauge.source is not ValueSource.USER_CONFIRMED:
        yield message(
            CheckCode.GAUGE_NOT_CONFIRMED,
            Severity.WARNING,
            "The gauge is not confirmed, so the finished size may be wrong.",
            "Measure a relaxed swatch and confirm the gauge.",
        )


def _rows_where(section: Section, matches: Callable[[int], bool]) -> tuple[Location, ...]:
    """Return the full width of every row whose number of colours matches."""
    return tuple(
        Location(row=row, first_stitch=0, last_stitch=section.stitches - 1)
        for row, cells in enumerate(section.cells)
        if matches(len(set(cells)))
    )


def _has_floats(section: Section) -> bool:
    structure = section.structure
    return isinstance(structure, Jacquard) and structure.back is JacquardBack.FLOATS


def _long_floats(section: Section, limit: int, wraps: bool) -> Iterator[Location]:
    """Find gaps between two uses of a colour in a row that exceed the limit.

    When the section wraps, the last use in a row is followed by the first.
    """
    width = section.stitches
    for row, cells in enumerate(section.cells):
        found: list[Location] = []
        for color in set(cells):
            uses = [stitch for stitch, cell in enumerate(cells) if cell == color]
            next_uses = uses[1:] + ([uses[0] + width] if wraps else [])
            found.extend(
                Location(row=row, first_stitch=(use + 1) % width, last_stitch=(after - 1) % width)
                for use, after in zip(uses, next_uses, strict=False)
                if after - use - 1 > limit
            )
        yield from sorted(found, key=lambda location: location.first_stitch)


def _isolated_stitches(section: Section, wraps: bool) -> Iterator[Location]:
    """Find stitches without the same colour directly left, right, above or below."""
    cells, width = section.cells, section.stitches
    for row, colors in enumerate(cells):
        for stitch, color in enumerate(colors):
            sides = {stitch - 1, stitch + 1}
            if wraps:
                sides = {side % width for side in sides} - {stitch}
            neighbours = [colors[side] for side in sides if 0 <= side < width]
            neighbours += [
                cells[near][stitch] for near in (row - 1, row + 1) if 0 <= near < len(cells)
            ]
            if color not in neighbours:
                yield Location(row=row, first_stitch=stitch, last_stitch=stitch)
