from decimal import Decimal

import pytest

from knit_engine.errors import DimensionError
from knit_engine.gauge import Gauge, ValueSource
from knit_engine.palette import Palette, YarnColor
from knit_engine.pattern import BeaniePattern, Construction
from knit_engine.placement import Placement, place_motif
from knit_engine.section import Section, SectionKind
from knit_engine.structure import Jacquard, JacquardBack
from knit_engine.validation import ValidationLimits, validate_pattern

Cells = tuple[tuple[int, ...], ...]


def test_repeat_that_fits_has_no_leftovers() -> None:
    placed = place_motif(((0, 1),), stitches=6, rows=2, placement=Placement.REPEATED)

    assert placed.cells == ((0, 1, 0, 1, 0, 1),) * 2
    assert (placed.leftover_stitches, placed.leftover_rows) == (0, 0)


def test_incomplete_repeat_is_cut_at_the_far_edge_and_reported() -> None:
    motif = ((0, 1), (1, 1))

    placed = place_motif(motif, stitches=5, rows=3, placement=Placement.REPEATED)

    assert placed.cells == ((0, 1, 0, 1, 0), (1, 1, 1, 1, 1), (0, 1, 0, 1, 0))
    assert (placed.leftover_stitches, placed.leftover_rows) == (1, 1)


def test_uneven_space_goes_to_the_right_and_above() -> None:
    placed = place_motif(((1,),), stitches=4, rows=4, placement=Placement.CENTERED)

    assert placed.cells == ((0, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))
    assert (placed.leftover_stitches, placed.leftover_rows) == (0, 0)


def test_centred_motif_keeps_its_direction_and_uses_the_background() -> None:
    placed = place_motif(
        ((0, 0), (1, 0)), stitches=4, rows=2, placement=Placement.CENTERED, background=2
    )

    assert placed.cells == ((2, 0, 0, 2), (2, 1, 0, 2))


@pytest.mark.parametrize("motif", [((0, 1, 0),), ((0,), (1,), (0,))])
def test_centred_motif_must_fit(motif: Cells) -> None:
    with pytest.raises(DimensionError, match="does not fit"):
        place_motif(motif, stitches=2, rows=2, placement=Placement.CENTERED)


@pytest.mark.parametrize("motif", [(), ((),), ((0, 1), (0,))])
def test_rejects_invalid_motif(motif: Cells) -> None:
    with pytest.raises(ValueError, match="rectangular"):
        place_motif(motif, stitches=4, rows=4, placement=Placement.REPEATED)


@pytest.mark.parametrize(("stitches", "rows"), [(0, 2), (2, 0)])
def test_rejects_impossible_section(stitches: int, rows: int) -> None:
    with pytest.raises(ValueError, match="at least 1"):
        place_motif(((0,),), stitches, rows, Placement.REPEATED)


def test_placed_motif_works_in_a_pattern() -> None:
    placed = place_motif(((0, 0, 1, 1),), stitches=8, rows=2, placement=Placement.REPEATED)
    gauge = Gauge(
        wales_per_10cm=Decimal(20),
        courses_per_10cm=Decimal(28),
        source=ValueSource.USER_CONFIRMED,
    )
    pattern = BeaniePattern(
        construction=Construction.SEAMLESS,
        inner_layer_rows=0,
        palette=Palette(
            colors=(
                YarnColor(name="White", display_hex="#FFFFFF"),
                YarnColor(name="Navy", display_hex="#1A2B3C"),
            )
        ),
        sections=(
            Section(
                kind=SectionKind.BODY,
                structure=Jacquard(back=JacquardBack.FLOATS),
                gauge=gauge,
                cells=placed.cells,
            ),
        ),
    )

    report = validate_pattern(pattern, ValidationLimits(max_colors_per_row=2, max_float_stitches=2))

    assert report.messages == ()
