from decimal import Decimal

import pytest
from pydantic import ValidationError

from knit_engine.gauge import Gauge, ValueSource
from knit_engine.palette import Palette, YarnColor
from knit_engine.pattern import BeaniePattern, Construction
from knit_engine.section import Section, SectionKind, Shaping
from knit_engine.structure import Jacquard, JacquardBack, Plain, Rib

PALETTE = Palette(
    colors=(
        YarnColor(name="Navy", display_hex="#1A2B3C"),
        YarnColor(name="White", display_hex="#FFFFFF"),
    )
)
GAUGE = Gauge(
    wales_per_10cm=Decimal(20),
    courses_per_10cm=Decimal(28),
    source=ValueSource.USER_CONFIRMED,
)


def make_section(
    kind: SectionKind,
    stitches: int = 8,
    rows: int = 2,
    change: int | None = None,
    color: int = 0,
) -> Section:
    structures: dict[SectionKind, Plain | Rib | Jacquard] = {
        SectionKind.CUFF: Rib(knit=2, purl=2),
        SectionKind.BODY: Jacquard(back=JacquardBack.FLOATS),
        SectionKind.CROWN: Plain(),
    }
    return Section(
        kind=kind,
        structure=structures[kind],
        gauge=GAUGE,
        cells=((color,) * stitches,) * rows,
        shaping_from_previous=(
            None if change is None else Shaping(stitch_change=change, description="Decrease")
        ),
    )


def make_pattern(
    *sections: Section,
    construction: Construction = Construction.FLAT_SEAMED,
    seam: int = 0,
) -> BeaniePattern:
    return BeaniePattern(
        construction=construction,
        seam_stitches_per_side=seam,
        palette=PALETTE,
        sections=sections,
    )


CUFF = make_section(SectionKind.CUFF, rows=4)
BODY = make_section(SectionKind.BODY, rows=6)
CROWN = make_section(SectionKind.CROWN)


def test_body_alone_is_a_valid_pattern() -> None:
    assert make_pattern(BODY).total_rows == 6


def test_cuff_is_optional_and_comes_first() -> None:
    assert make_pattern(CUFF, BODY).total_rows == 10


def test_crown_can_narrow_in_steps() -> None:
    pattern = make_pattern(
        CUFF,
        BODY,
        make_section(SectionKind.CROWN, stitches=6, change=-2),
        make_section(SectionKind.CROWN, stitches=4, change=-2),
    )

    assert [section.stitches for section in pattern.sections] == [8, 8, 6, 4]
    assert pattern.total_rows == 14


@pytest.mark.parametrize(
    "sections",
    [
        (),
        (CUFF,),
        (BODY, BODY),
        (CUFF, CUFF, BODY),
        (BODY, CUFF),
        (CROWN, BODY),
    ],
)
def test_rejects_sections_out_of_knitting_order(sections: tuple[Section, ...]) -> None:
    with pytest.raises(ValidationError, match="order"):
        make_pattern(*sections)


def test_rejects_colour_missing_from_the_palette() -> None:
    with pytest.raises(ValidationError, match="body.*colour 2"):
        make_pattern(CUFF, make_section(SectionKind.BODY, color=2))


def test_rejects_unexplained_width_change() -> None:
    with pytest.raises(ValidationError, match="crown.*6 stitches.*expected 8"):
        make_pattern(BODY, make_section(SectionKind.CROWN, stitches=6))


def test_rejects_wrong_stated_width_change() -> None:
    with pytest.raises(ValidationError, match="crown.*6 stitches.*expected 7"):
        make_pattern(BODY, make_section(SectionKind.CROWN, stitches=6, change=-1))


def test_first_section_has_nothing_to_be_shaped_from() -> None:
    with pytest.raises(ValidationError, match="first section"):
        make_pattern(make_section(SectionKind.BODY, change=-2))


def test_seamless_pattern_has_no_seam_stitches() -> None:
    with pytest.raises(ValidationError, match="seamless"):
        make_pattern(BODY, construction=Construction.SEAMLESS, seam=1)


def test_seam_cannot_be_negative() -> None:
    with pytest.raises(ValidationError, match="seam_stitches_per_side"):
        make_pattern(BODY, seam=-1)


def test_construction_must_be_stated() -> None:
    data = make_pattern(BODY).model_dump(mode="json")
    del data["construction"]

    with pytest.raises(ValidationError, match="construction"):
        BeaniePattern.model_validate(data)


@pytest.mark.parametrize(
    ("construction", "seam"),
    [(Construction.FLAT_SEAMED, 1), (Construction.SEAMLESS, 0)],
)
def test_saved_pattern_reads_back_unchanged(construction: Construction, seam: int) -> None:
    pattern = make_pattern(
        CUFF,
        BODY,
        make_section(SectionKind.CROWN, stitches=6, change=-2),
        construction=construction,
        seam=seam,
    )

    assert BeaniePattern.model_validate_json(pattern.model_dump_json()) == pattern


def test_rejects_unknown_schema_version() -> None:
    data = make_pattern(BODY).model_dump(mode="json")
    data["schema_version"] = "9.9"

    with pytest.raises(ValidationError, match="schema_version"):
        BeaniePattern.model_validate(data)
