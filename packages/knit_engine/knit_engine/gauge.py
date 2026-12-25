"""Fabric gauge: how many stitches and rows fit in 10 cm of knitted fabric."""

from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

# The upper limit only catches typing errors. It is not a machine limit.
_Density = Annotated[Decimal, Field(gt=0, le=500)]


class ValueSource(StrEnum):
    """Where a value came from, so an estimate never looks like a fact."""

    ESTIMATED = "estimated"
    USER_CONFIRMED = "user_confirmed"
    DEFAULT = "default"


class Gauge(BaseModel):
    """Fabric gauge measured on a relaxed swatch, not the needle gauge of a machine."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    wales_per_10cm: _Density
    courses_per_10cm: _Density
    source: ValueSource

    @property
    def stitch_aspect_ratio(self) -> Decimal:
        """Stitch width divided by stitch height."""
        return self.courses_per_10cm / self.wales_per_10cm
