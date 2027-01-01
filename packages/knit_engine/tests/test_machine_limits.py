import pytest
from pydantic import ValidationError
from test_validation import make_pattern, make_section, plain_rows

from knit_engine.pattern import BeaniePattern, Construction
from knit_engine.section import SectionKind
from knit_engine.structure import Jacquard, JacquardBack, Plain, Rib
from knit_engine.validation import (
    CheckCode,
    MachineLimits,
    Severity,
    ValidationLimits,
    ValidationReport,
    validate_pattern,
)

NEEDLES, YARNS, BEDS = (
    CheckCode.TOO_MANY_STITCHES,
    CheckCode.TOO_MANY_YARNS,
    CheckCode.NEEDS_BOTH_BEDS,
)


def check(
    pattern: BeaniePattern, needles: int | None = None, yarn_carriers: int | None = None
) -> ValidationReport:
    machine = MachineLimits(name="Test machine", needles=needles, yarn_carriers=yarn_carriers)
    return validate_pattern(pattern, ValidationLimits(machine=machine))


def codes(report: ValidationReport) -> set[CheckCode]:
    return {message.code for message in report.messages}


@pytest.mark.parametrize("structure", [Plain(), Jacquard(back=JacquardBack.KNITTED)])
def test_flat_fabric_needs_one_needle_for_each_stitch(structure: Plain | Jacquard) -> None:
    pattern = make_pattern(make_section(plain_rows(20), structure))
    assert NEEDLES not in codes(check(pattern, needles=20))

    report = check(pattern, needles=19)
    (message,) = [message for message in report.messages if message.code is NEEDLES]
    assert (message.severity, message.section_kind) == (Severity.ERROR, SectionKind.BODY)
    assert not report.can_export


def test_seam_stitches_need_needles_too() -> None:
    pattern = make_pattern(make_section(plain_rows(20), Plain())).model_copy(
        update={"seam_stitches_per_side": 1}
    )
    assert NEEDLES in codes(check(pattern, needles=21))
    assert NEEDLES not in codes(check(pattern, needles=22))


@pytest.mark.parametrize(
    ("structure", "construction"),
    [(Rib(knit=2, purl=2), Construction.FLAT_SEAMED), (Plain(), Construction.SEAMLESS)],
)
def test_fabric_that_can_use_both_beds(structure: Plain | Rib, construction: Construction) -> None:
    pattern = make_pattern(make_section(plain_rows(20), structure), construction=construction)
    assert not codes(check(pattern, needles=20)) & {NEEDLES, BEDS}
    both = check(pattern, needles=10)
    assert BEDS in codes(both) and NEEDLES not in codes(both)
    assert both.can_export
    assert NEEDLES in codes(check(pattern, needles=9))


def test_every_yarn_of_the_pattern_needs_a_carrier() -> None:
    cuff = make_section(((0, 0),), Plain(), SectionKind.CUFF)
    body = make_section(((1, 1),), Plain())
    pattern = make_pattern(cuff, body)  # The third colour of the palette is not used.
    assert YARNS not in codes(check(pattern, yarn_carriers=2))

    report = check(pattern, yarn_carriers=1)
    (message,) = [message for message in report.messages if message.code is YARNS]
    assert (message.section_index, message.section_kind) == (None, None)
    assert not report.can_export


def test_unknown_numbers_are_not_checked() -> None:
    pattern = make_pattern(make_section(plain_rows(4), Plain()))
    nothing = validate_pattern(pattern, ValidationLimits())
    assert nothing.machine is None
    for report in (nothing, check(pattern)):
        assert {NEEDLES, YARNS} <= set(report.not_checked)
    both = check(pattern, needles=100, yarn_carriers=8)
    assert not {NEEDLES, YARNS} & set(both.not_checked)
    assert both.machine is not None and both.machine.name == "Test machine"
    # Other limits of the machine stay unknown.
    assert CheckCode.MACHINE_LIMITS in both.not_checked


@pytest.mark.parametrize("change", [{"needles": 0}, {"yarn_carriers": 5001}, {"name": " "}])
def test_unusable_machine_details(change: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        MachineLimits.model_validate({"name": "M"} | change)
