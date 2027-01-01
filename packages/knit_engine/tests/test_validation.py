from decimal import Decimal

import pytest
from pydantic import ValidationError

from knit_engine.gauge import Gauge, ValueSource
from knit_engine.palette import Palette, YarnColor
from knit_engine.pattern import BeaniePattern, Construction
from knit_engine.section import Section, SectionKind
from knit_engine.structure import Jacquard, JacquardBack, Plain, Rib
from knit_engine.validation import (
    CheckCode,
    Location,
    Severity,
    ValidationLimits,
    validate_pattern,
)

Cells = tuple[tuple[int, ...], ...]

PALETTE = Palette(
    colors=(
        YarnColor(name="Navy", display_hex="#1A2B3C"),
        YarnColor(name="White", display_hex="#FFFFFF"),
        YarnColor(name="Red", display_hex="#CC0000"),
    )
)
FLOATING_JACQUARD = Jacquard(back=JacquardBack.FLOATS)


def make_section(
    cells: Cells,
    structure: Plain | Rib | Jacquard = FLOATING_JACQUARD,
    kind: SectionKind = SectionKind.BODY,
    source: ValueSource = ValueSource.USER_CONFIRMED,
) -> Section:
    return Section(
        kind=kind,
        structure=structure,
        gauge=Gauge(wales_per_10cm=Decimal(20), courses_per_10cm=Decimal(28), source=source),
        cells=cells,
    )


def make_pattern(
    *sections: Section, construction: Construction = Construction.FLAT_SEAMED
) -> BeaniePattern:
    return BeaniePattern(
        construction=construction, inner_layer_rows=0, palette=PALETTE, sections=sections
    )


def plain_rows(stitches: int, rows: int = 2) -> Cells:
    return ((0,) * stitches,) * rows


def test_clean_pattern_can_be_exported() -> None:
    pattern = make_pattern(make_section(plain_rows(4), structure=Plain()))

    report = validate_pattern(pattern, ValidationLimits(max_colors_per_row=2))

    assert report.messages == ()
    assert report.can_export


def test_too_many_colours_lists_every_affected_row() -> None:
    cells = (
        (0, 0, 0, 1, 1, 1),
        (0, 0, 1, 1, 2, 2),
        (0, 0, 0, 1, 1, 1),
        (2, 2, 1, 1, 0, 0),
    )
    pattern = make_pattern(make_section(cells))

    report = validate_pattern(pattern, ValidationLimits(max_colors_per_row=2))

    (message,) = report.messages
    assert message.code is CheckCode.TOO_MANY_COLORS
    assert message.severity is Severity.ERROR
    assert (message.section_index, message.section_kind) == (0, SectionKind.BODY)
    assert message.locations == (
        Location(row=1, first_stitch=0, last_stitch=5),
        Location(row=3, first_stitch=0, last_stitch=5),
    )
    assert not report.can_export


def test_colours_exactly_at_the_limit_are_allowed() -> None:
    pattern = make_pattern(make_section(((0, 0, 1, 1, 2, 2),)))

    report = validate_pattern(pattern, ValidationLimits(max_colors_per_row=3))

    assert report.messages == ()


@pytest.mark.parametrize("structure", [Plain(), Rib(knit=1, purl=1)])
def test_several_colours_in_a_row_need_jacquard(structure: Plain | Rib) -> None:
    pattern = make_pattern(make_section(((0, 0, 0, 0), (0, 0, 1, 1)), structure=structure))

    report = validate_pattern(pattern, ValidationLimits())

    (message,) = report.messages
    assert message.code is CheckCode.COLORS_NEED_JACQUARD
    assert message.severity is Severity.ERROR
    assert message.locations == (Location(row=1, first_stitch=0, last_stitch=3),)
    assert not report.can_export


def test_stripes_do_not_need_jacquard() -> None:
    pattern = make_pattern(make_section(((0, 0), (1, 1)), structure=Plain()))

    assert validate_pattern(pattern, ValidationLimits()).messages == ()


def test_rib_that_fits_the_width_is_clean() -> None:
    pattern = make_pattern(make_section(plain_rows(8), structure=Rib(knit=2, purl=2)))

    assert validate_pattern(pattern, ValidationLimits()).messages == ()


def test_rib_that_does_not_fit_is_a_warning() -> None:
    pattern = make_pattern(make_section(plain_rows(10), structure=Rib(knit=2, purl=2)))

    report = validate_pattern(pattern, ValidationLimits())

    (message,) = report.messages
    assert message.code is CheckCode.RIB_REPEAT
    assert message.severity is Severity.WARNING
    assert report.can_export


@pytest.mark.parametrize("source", [ValueSource.ESTIMATED, ValueSource.DEFAULT])
def test_unconfirmed_gauge_is_a_warning(source: ValueSource) -> None:
    pattern = make_pattern(make_section(plain_rows(4), source=source))

    report = validate_pattern(pattern, ValidationLimits())

    (message,) = report.messages
    assert message.code is CheckCode.GAUGE_NOT_CONFIRMED
    assert message.severity is Severity.WARNING
    assert report.can_export


def test_messages_follow_section_order_then_check_order() -> None:
    cuff = make_section(
        ((0, 1, 0),),
        structure=Rib(knit=1, purl=1),
        kind=SectionKind.CUFF,
        source=ValueSource.ESTIMATED,
    )
    body = make_section(((0, 1, 2),))

    report = validate_pattern(make_pattern(cuff, body), ValidationLimits(max_colors_per_row=1))

    assert [(message.section_index, message.code) for message in report.messages] == [
        (0, CheckCode.TOO_MANY_COLORS),
        (0, CheckCode.COLORS_NEED_JACQUARD),
        (0, CheckCode.ISOLATED_STITCH),
        (0, CheckCode.RIB_REPEAT),
        (0, CheckCode.GAUGE_NOT_CONFIRMED),
        (1, CheckCode.TOO_MANY_COLORS),
        (1, CheckCode.ISOLATED_STITCH),
    ]


def test_missing_colour_limit_is_reported_as_not_checked() -> None:
    pattern = make_pattern(make_section(((0, 1, 2),)))

    without_limit = validate_pattern(pattern, ValidationLimits())
    with_limit = validate_pattern(pattern, ValidationLimits(max_colors_per_row=3))

    assert CheckCode.TOO_MANY_COLORS in without_limit.not_checked
    assert CheckCode.TOO_MANY_COLORS not in with_limit.not_checked


def test_machine_limits_are_never_reported_as_checked() -> None:
    limits = ValidationLimits(max_colors_per_row=3, max_float_stitches=5)

    report = validate_pattern(make_pattern(make_section(plain_rows(4))), limits)

    assert CheckCode.MACHINE_LIMITS in report.not_checked


@pytest.mark.parametrize(
    ("field", "value"), [("max_colors_per_row", 0), ("max_float_stitches", -1)]
)
def test_rejects_impossible_limits(field: str, value: int) -> None:
    with pytest.raises(ValidationError, match=field):
        ValidationLimits.model_validate({field: value})


def find_locations(
    cells: Cells,
    code: CheckCode,
    construction: Construction = Construction.FLAT_SEAMED,
    max_float: int | None = None,
) -> list[tuple[int, int, int]]:
    pattern = make_pattern(make_section(cells), construction=construction)
    report = validate_pattern(pattern, ValidationLimits(max_float_stitches=max_float))
    return [
        (location.row, location.first_stitch, location.last_stitch)
        for message in report.messages
        if message.code is code
        for location in message.locations
    ]


@pytest.mark.parametrize(
    ("row", "construction", "limit", "expected"),
    [
        ((0, 1, 1, 1, 0, 0), Construction.FLAT_SEAMED, 3, []),
        ((0, 1, 1, 1, 0, 0), Construction.FLAT_SEAMED, 2, [(0, 1, 3)]),
        ((0, 1, 1, 1, 0, 0), Construction.SEAMLESS, 2, [(0, 1, 3), (0, 4, 0)]),
        ((0, 0, 1, 0, 0, 0), Construction.FLAT_SEAMED, 2, []),
        ((0, 0, 1, 0, 0, 0), Construction.SEAMLESS, 4, [(0, 3, 1)]),
        ((0, 0, 1, 0, 0, 0), Construction.SEAMLESS, 5, []),
        ((0, 0, 0), Construction.SEAMLESS, 0, []),
    ],
)
def test_finds_floats_longer_than_the_limit(
    row: tuple[int, ...],
    construction: Construction,
    limit: int,
    expected: list[tuple[int, int, int]],
) -> None:
    found = find_locations((row,), CheckCode.FLOAT_TOO_LONG, construction, limit)

    assert found == expected


def test_long_float_is_a_warning() -> None:
    pattern = make_pattern(make_section(((0, 1, 1, 0), (0, 1, 1, 0))))

    report = validate_pattern(pattern, ValidationLimits(max_float_stitches=1))

    assert [(message.code, message.severity) for message in report.messages] == [
        (CheckCode.FLOAT_TOO_LONG, Severity.WARNING)
    ]
    assert report.can_export


def test_knitted_back_has_no_floats() -> None:
    section = make_section(((0, 1, 1, 1, 0),), structure=Jacquard(back=JacquardBack.KNITTED))

    report = validate_pattern(make_pattern(section), ValidationLimits(max_float_stitches=1))

    assert CheckCode.FLOAT_TOO_LONG not in [message.code for message in report.messages]


def test_missing_float_limit_matters_only_when_there_are_floats() -> None:
    floating = make_pattern(make_section(plain_rows(4)))
    plain = make_pattern(make_section(plain_rows(4), structure=Plain()))

    assert CheckCode.FLOAT_TOO_LONG in validate_pattern(floating, ValidationLimits()).not_checked
    assert CheckCode.FLOAT_TOO_LONG not in validate_pattern(plain, ValidationLimits()).not_checked


@pytest.mark.parametrize(
    ("cells", "construction", "expected"),
    [
        (((0, 0, 0), (0, 1, 0), (0, 0, 0)), Construction.FLAT_SEAMED, [(1, 1, 1)]),
        (((1, 0, 1),), Construction.FLAT_SEAMED, [(0, 0, 0), (0, 1, 1), (0, 2, 2)]),
        (((1, 0, 1),), Construction.SEAMLESS, [(0, 1, 1)]),
        (((0, 0, 1, 0, 0), (0, 0, 1, 0, 0)), Construction.FLAT_SEAMED, []),
        (((0,),), Construction.SEAMLESS, [(0, 0, 0)]),
    ],
)
def test_finds_isolated_stitches(
    cells: Cells, construction: Construction, expected: list[tuple[int, int, int]]
) -> None:
    assert find_locations(cells, CheckCode.ISOLATED_STITCH, construction) == expected


def test_isolated_stitches_are_a_warning_and_always_checked() -> None:
    pattern = make_pattern(make_section(((0, 0, 0), (0, 1, 0), (0, 0, 0))))

    report = validate_pattern(pattern, ValidationLimits())

    assert [message.severity for message in report.messages] == [Severity.WARNING]
    assert CheckCode.ISOLATED_STITCH not in report.not_checked
