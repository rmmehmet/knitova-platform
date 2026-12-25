from decimal import Decimal

import pytest
from pydantic import ValidationError

from knit_engine.gauge import Gauge, ValueSource
from knit_engine.section import Section, SectionKind, Shaping
from knit_engine.structure import Jacquard, JacquardBack, Rib

Cells = tuple[tuple[int, ...], ...]

GAUGE = Gauge(
    wales_per_10cm=Decimal(20),
    courses_per_10cm=Decimal(28),
    source=ValueSource.USER_CONFIRMED,
)


def make_section(cells: Cells) -> Section:
    return Section(
        kind=SectionKind.BODY,
        structure=Jacquard(back=JacquardBack.FLOATS),
        gauge=GAUGE,
        cells=cells,
    )


def test_display_puts_the_first_knitted_row_at_the_bottom() -> None:
    section = make_section(cells=((0, 1, 1), (0, 0, 1)))

    assert (section.stitches, section.rows) == (3, 2)
    assert section.display_rows() == ((0, 0, 1), (0, 1, 1))


@pytest.mark.parametrize("cells", [(), ((),), ((0, 1), (0,)), ((-1,),)])
def test_rejects_invalid_grid(cells: Cells) -> None:
    with pytest.raises(ValidationError, match="cells"):
        make_section(cells=cells)


def test_structure_is_chosen_by_kind() -> None:
    data = make_section(cells=((0,),)).model_dump(mode="json")
    data["structure"] = {"kind": "rib", "knit": 2, "purl": 2}

    assert Section.model_validate(data).structure == Rib(knit=2, purl=2)


def test_rejects_unknown_structure() -> None:
    data = make_section(cells=((0,),)).model_dump(mode="json")
    data["structure"] = {"kind": "lace"}

    with pytest.raises(ValidationError, match="structure"):
        Section.model_validate(data)


@pytest.mark.parametrize(("knit", "purl"), [(0, 2), (2, 0)])
def test_rib_needs_knit_and_purl_stitches(knit: int, purl: int) -> None:
    with pytest.raises(ValidationError):
        Rib(knit=knit, purl=purl)


def test_shaping_must_change_the_width() -> None:
    with pytest.raises(ValidationError, match="stitch_change"):
        Shaping(stitch_change=0, description="No change")


def test_shaping_needs_a_description() -> None:
    with pytest.raises(ValidationError, match="description"):
        Shaping(stitch_change=-2, description=" ")
