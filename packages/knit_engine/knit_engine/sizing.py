"""Convert a finished size in millimetres to stitch and row counts."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from knit_engine.errors import DimensionError
from knit_engine.gauge import Gauge

# The upper limit only catches typing errors. It is not a machine limit.
_Length = Annotated[Decimal, Field(gt=0, le=5000)]

_GAUGE_LENGTH_MM = 100
_SIZE_PRECISION_MM = Decimal("0.01")


class PanelRequest(BaseModel):
    """The finished size the user wants, without seams."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    width_mm: _Length
    height_mm: _Length
    stitch_multiple: int = Field(default=1, ge=1)
    row_multiple: int = Field(default=1, ge=1)
    seam_stitches_per_side: int = Field(default=0, ge=0)


class PanelSize(BaseModel):
    """The size that can be knitted. Lengths exclude the seams."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    stitches: int
    rows: int
    seam_stitches_per_side: int
    width_mm: Decimal
    height_mm: Decimal
    width_difference_mm: Decimal
    height_difference_mm: Decimal

    @property
    def total_stitches(self) -> int:
        """Stitches to knit, including both seams."""
        return self.stitches + 2 * self.seam_stitches_per_side


def calculate_panel_size(request: PanelRequest, gauge: Gauge) -> PanelSize:
    """Return the nearest knittable size and how far it is from the request.

    Raises:
        DimensionError: If a side is too small for one stitch, row or repeat.
    """
    stitches = _count("width_mm", request.width_mm, gauge.wales_per_10cm, request.stitch_multiple)
    rows = _count("height_mm", request.height_mm, gauge.courses_per_10cm, request.row_multiple)
    width_mm = length_mm(stitches, gauge.wales_per_10cm)
    height_mm = length_mm(rows, gauge.courses_per_10cm)

    return PanelSize(
        stitches=stitches,
        rows=rows,
        seam_stitches_per_side=request.seam_stitches_per_side,
        width_mm=width_mm,
        height_mm=height_mm,
        width_difference_mm=width_mm - request.width_mm,
        height_difference_mm=height_mm - request.height_mm,
    )


def _count(field: str, requested_mm: Decimal, per_10cm: Decimal, multiple: int) -> int:
    whole = round_half_up(requested_mm * per_10cm / _GAUGE_LENGTH_MM)
    count = round_half_up(Decimal(whole) / multiple) * multiple
    if count == 0:
        smallest_mm = length_mm(multiple, per_10cm)
        raise DimensionError(
            f"{field} is too small: {requested_mm} mm was requested, "
            f"but one repeat of {multiple} needs {smallest_mm} mm."
        )
    return count


def length_mm(count: int, per_10cm: Decimal) -> Decimal:
    """Return the length of a number of stitches or rows, to 0.01 mm."""
    exact = Decimal(count * _GAUGE_LENGTH_MM) / per_10cm
    return exact.quantize(_SIZE_PRECISION_MM, rounding=ROUND_HALF_UP)


def round_half_up(value: Decimal) -> int:
    """Round to the nearest whole number, halves up."""
    return int(value.to_integral_value(rounding=ROUND_HALF_UP))
