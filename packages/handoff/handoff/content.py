"""What the technical sheet and the preview say, independent of their format."""

from collections import Counter
from dataclasses import dataclass
from decimal import Decimal

from handoff.texts import Texts
from knit_engine.finishing import CrownClosing, Darts, Gathered
from knit_engine.pattern import BeaniePattern, Construction
from knit_engine.section import Section
from knit_engine.sizing import length_mm
from knit_engine.structure import Jacquard, Rib, Structure
from knit_engine.validation import Location, Message, ValidationReport

_MAX_LOCATIONS = 10
_NONE = "–"


@dataclass(frozen=True)
class Yarn:
    display_hex: str
    cells: tuple[str, ...]


@dataclass(frozen=True)
class Problem:
    heading: str
    advice: str
    locations: str


@dataclass(frozen=True)
class SheetContent:
    facts: tuple[tuple[str, str], ...]
    sections: tuple[tuple[str, ...], ...]
    yarns: tuple[Yarn, ...]
    problems: tuple[Problem, ...]
    not_checked: tuple[str, ...]


def build_content(pattern: BeaniePattern, report: ValidationReport, texts: Texts) -> SheetContent:
    facts = [
        (texts.construction, texts.constructions[pattern.construction]),
        (texts.total_rows, str(pattern.total_rows)),
        (texts.turn_up, _turn_up(pattern, texts)),
        (texts.crown_closing, _crown_closing(pattern.crown_closing, texts)),
    ]
    if pattern.construction is Construction.FLAT_SEAMED:
        facts.append((texts.seam, str(pattern.seam_stitches_per_side)))
    return SheetContent(
        facts=tuple(facts),
        sections=tuple(_section_row(section, texts) for section in pattern.sections),
        yarns=_yarns(pattern),
        problems=tuple(_problem(message, texts) for message in report.messages),
        not_checked=tuple(texts.checks[code].name for code in report.not_checked),
    )


def turn_up_rows_by_section(pattern: BeaniePattern) -> tuple[int, ...]:
    """Return how many rows of each section belong to the turn-up."""
    remaining = pattern.turn_up_rows
    covered = []
    for section in pattern.sections:
        rows = min(remaining, section.rows)
        covered.append(rows)
        remaining -= rows
    return tuple(covered)


def _turn_up(pattern: BeaniePattern, texts: Texts) -> str:
    if not pattern.turn_up_rows:
        return texts.none
    height = sum(
        (
            length_mm(rows, section.gauge.courses_per_10cm)
            for rows, section in zip(
                turn_up_rows_by_section(pattern), pattern.sections, strict=True
            )
        ),
        Decimal(0),
    )
    return f"{pattern.turn_up_rows} {texts.rows}, {_millimetres(height, texts)} mm"


def _crown_closing(closing: CrownClosing | None, texts: Texts) -> str:
    if closing is None:
        return texts.not_stated
    if isinstance(closing, Darts):
        return texts.darts.format(count=closing.count, height=_number(closing.height_mm, texts))
    return texts.gathered if isinstance(closing, Gathered) else texts.closing_seam


def _section_row(section: Section, texts: Texts) -> tuple[str, ...]:
    gauge, shaping = section.gauge, section.shaping_from_previous
    width = length_mm(section.stitches, gauge.wales_per_10cm)
    height = length_mm(section.rows, gauge.courses_per_10cm)
    return (
        texts.section_names[section.kind],
        _structure(section.structure, texts),
        f"{section.stitches} × {section.rows}",
        f"{_number(gauge.wales_per_10cm, texts)} × {_number(gauge.courses_per_10cm, texts)}",
        texts.sources[gauge.source],
        f"{_millimetres(width, texts)} × {_millimetres(height, texts)}",
        f"{shaping.stitch_change:+d}: {shaping.description}" if shaping else _NONE,
    )


def _structure(structure: Structure, texts: Texts) -> str:
    if isinstance(structure, Rib):
        return texts.rib.format(knit=structure.knit, purl=structure.purl)
    if isinstance(structure, Jacquard):
        return texts.jacquard.format(back=texts.jacquard_backs[structure.back])
    return texts.plain


def _yarns(pattern: BeaniePattern) -> tuple[Yarn, ...]:
    used = Counter(cell for section in pattern.sections for row in section.cells for cell in row)
    return tuple(
        Yarn(
            display_hex=color.display_hex,
            cells=(color.name, color.display_hex, color.yarn_reference or _NONE, str(used[index])),
        )
        for index, color in enumerate(pattern.palette.colors)
    )


def _problem(message: Message, texts: Texts) -> Problem:
    check = texts.checks[message.code]
    severity = texts.severities[message.severity]
    section = texts.section_names[message.section_kind]
    return Problem(
        heading=f"{severity} · {section}: {check.problem}",
        advice=check.advice,
        locations=_locations(message.locations, texts),
    )


def _locations(locations: tuple[Location, ...], texts: Texts) -> str:
    """List the first places, counted from 1 as people do."""
    if not locations:
        return ""
    shown = [
        f"{texts.row} {place.row + 1}: {texts.stitch} {_stitches(place)}"
        for place in locations[:_MAX_LOCATIONS]
    ]
    text = f"{len(locations)} {texts.places} – " + "; ".join(shown)
    hidden = len(locations) - len(shown)
    return f"{text}; {texts.more_places.format(count=hidden)}" if hidden else text


def _stitches(place: Location) -> str:
    first, last = place.first_stitch + 1, place.last_stitch + 1
    return str(first) if first == last else f"{first}–{last}"


def _millimetres(value: Decimal, texts: Texts) -> str:
    return _number(round(value, 1), texts)


def _number(value: Decimal, texts: Texts) -> str:
    text = f"{value:f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", texts.decimal_mark)
