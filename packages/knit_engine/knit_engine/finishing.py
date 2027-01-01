"""Work done after knitting, which does not change the stitch grid."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class Darts(BaseModel):
    """Sewn darts that narrow the crown."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["darts"] = "darts"
    count: int = Field(ge=1)
    # The upper limit only catches typing errors. It is not a technical limit.
    height_mm: Decimal = Field(gt=0, le=500)


class Gathered(BaseModel):
    """The top edge is drawn together."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["gathered"] = "gathered"


class Seam(BaseModel):
    """The top edge is sewn closed."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["seam"] = "seam"


CrownClosing = Annotated[Darts | Gathered | Seam, Field(discriminator="kind")]
