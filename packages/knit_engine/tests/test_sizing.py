from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from knit_engine.errors import DimensionError
from knit_engine.gauge import Gauge, ValueSource
from knit_engine.sizing import PanelRequest, calculate_panel_size


def make_gauge(wales: str = "20", courses: str = "28") -> Gauge:
    return Gauge(
        wales_per_10cm=Decimal(wales),
        courses_per_10cm=Decimal(courses),
        source=ValueSource.USER_CONFIRMED,
    )


def make_request(
    width: str = "500",
    height: str = "50",
    stitch_multiple: int = 1,
    row_multiple: int = 1,
    seam: int = 0,
) -> PanelRequest:
    return PanelRequest(
        width_mm=Decimal(width),
        height_mm=Decimal(height),
        stitch_multiple=stitch_multiple,
        row_multiple=row_multiple,
        seam_stitches_per_side=seam,
    )


def test_exact_size_has_no_difference() -> None:
    size = calculate_panel_size(make_request(), make_gauge())

    assert (size.stitches, size.rows) == (100, 14)
    assert (size.width_mm, size.height_mm) == (Decimal(500), Decimal(50))
    assert size.width_difference_mm == 0
    assert size.height_difference_mm == 0


def test_half_a_stitch_rounds_up_and_reports_the_difference() -> None:
    size = calculate_panel_size(make_request(width="125"), make_gauge(wales="18"))

    assert size.stitches == 23
    assert size.width_mm == Decimal("127.78")
    assert size.width_difference_mm == Decimal("2.78")


def test_exact_half_is_not_lost_to_binary_rounding() -> None:
    # With float arithmetic this is 34.4999... and gives 34 stitches.
    size = calculate_panel_size(make_request(width="187.5"), make_gauge(wales="18.4"))

    assert size.stitches == 35


def test_stitches_round_to_the_nearest_repeat() -> None:
    size = calculate_panel_size(
        make_request(width="480", stitch_multiple=4), make_gauge(wales="21")
    )

    assert size.stitches == 100
    assert size.width_mm == Decimal("476.19")
    assert size.width_difference_mm == Decimal("-3.81")


def test_halfway_between_stitch_repeats_rounds_up() -> None:
    size = calculate_panel_size(make_request(width="110", stitch_multiple=4), make_gauge())

    assert size.stitches == 24
    assert size.width_difference_mm == Decimal(10)


def test_halfway_between_row_repeats_rounds_up() -> None:
    size = calculate_panel_size(make_request(row_multiple=4), make_gauge())

    assert size.rows == 16
    assert size.height_mm == Decimal("57.14")
    assert size.height_difference_mm == Decimal("7.14")


def test_seam_is_counted_separately_from_the_finished_size() -> None:
    size = calculate_panel_size(make_request(seam=1), make_gauge())

    assert size.stitches == 100
    assert size.seam_stitches_per_side == 1
    assert size.total_stitches == 102
    assert size.width_mm == Decimal(500)


@pytest.mark.parametrize(
    ("request_", "field"),
    [
        (make_request(width="2"), "width_mm"),
        (make_request(width="50", stitch_multiple=40), "width_mm"),
        (make_request(height="1"), "height_mm"),
    ],
)
def test_too_small_for_one_repeat_is_an_error(request_: PanelRequest, field: str) -> None:
    with pytest.raises(DimensionError, match=field):
        calculate_panel_size(request_, make_gauge())


@pytest.mark.parametrize("value", ["0", "-5", "NaN", "Infinity", "5001"])
@pytest.mark.parametrize("field", ["width_mm", "height_mm"])
def test_rejects_impossible_lengths(field: str, value: str) -> None:
    with pytest.raises(ValidationError, match=field):
        PanelRequest.model_validate({"width_mm": "500", "height_mm": "50", field: value})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("stitch_multiple", 0),
        ("row_multiple", 0),
        ("seam_stitches_per_side", -1),
        ("stitch_multipel", 4),
    ],
)
def test_rejects_invalid_options(field: str, value: int) -> None:
    with pytest.raises(ValidationError, match=field):
        PanelRequest.model_validate({"width_mm": "500", "height_mm": "50", field: value})


@given(
    width=st.decimals(min_value=100, max_value=1000, places=1),
    wales=st.decimals(min_value=10, max_value=80, places=1),
    multiple=st.integers(min_value=1, max_value=12),
)
def test_result_fits_the_repeat_and_is_repeatable(
    width: Decimal, wales: Decimal, multiple: int
) -> None:
    request = make_request(width=str(width), stitch_multiple=multiple)
    gauge = make_gauge(wales=str(wales))

    size = calculate_panel_size(request, gauge)

    assert size.stitches > 0
    assert size.stitches % multiple == 0
    assert calculate_panel_size(request, gauge) == size
