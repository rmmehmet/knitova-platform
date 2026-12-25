"""Knitting structures a section can use."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class JacquardBack(StrEnum):
    """What happens on the reverse side to colours not used on the face."""

    FLOATS = "floats"
    KNITTED = "knitted"


class Plain(BaseModel):
    """Plain knitting."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["plain"] = "plain"


class Rib(BaseModel):
    """Alternating columns of knit and purl stitches."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["rib"] = "rib"
    knit: int = Field(ge=1)
    purl: int = Field(ge=1)


class Jacquard(BaseModel):
    """Several colours in one row."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["jacquard"] = "jacquard"
    back: JacquardBack


Structure = Annotated[Plain | Rib | Jacquard, Field(discriminator="kind")]
