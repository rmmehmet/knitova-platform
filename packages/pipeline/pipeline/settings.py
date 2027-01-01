"""The settings file for one beanie."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from knit_engine.finishing import CrownClosing
from knit_engine.gauge import Gauge
from knit_engine.palette import HexColor, YarnColor
from knit_engine.pattern import Construction
from knit_engine.placement import Placement
from knit_engine.section import Shaping
from knit_engine.structure import Structure
from knit_engine.validation import ValidationLimits

# The upper limits only catch typing errors. They are not machine limits.
_Length = Annotated[Decimal, Field(gt=0, le=5000)]
_Count = Annotated[int, Field(ge=1, le=5000)]
_ColorNumber = Annotated[int, Field(ge=1)]
_Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

_ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class _Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class MotifGrid(_Settings):
    """A motif corrected by hand.

    The first row is knitted first. Each character is the position of a colour,
    counted from 0 and written as a hexadecimal digit.
    """

    colors: tuple[HexColor, ...] = Field(min_length=1, max_length=16)
    rows: tuple[str, ...] = Field(min_length=1, max_length=5000)


class MotifYarn(_Settings):
    """The yarn for one colour of the motif. What is None was not stated.

    `color` is the colour in the motif. It finds the yarn again when the order
    of the colours changes; `display_hex` only changes what is shown.
    """

    color: HexColor
    name: _ShortText | None = None
    yarn_reference: _ShortText | None = None
    display_hex: HexColor | None = None


class MotifSettings(_Settings):
    """A flat image, and how it fills the body. A corrected grid replaces the image."""

    image: _Text
    stitches: _Count
    placement: Placement
    max_colors: int = Field(ge=1, le=16)
    grid: MotifGrid | None = None
    yarns: tuple[MotifYarn, ...] = Field(default=(), max_length=16)


class CuffSettings(_Settings):
    height_mm: _Length
    structure: Structure
    color: _ColorNumber = 1
    gauge: Gauge


class BodySettings(_Settings):
    """The body. Its colour is None when it was not stated."""

    height_mm: _Length
    structure: Structure
    color: _ColorNumber | None = None
    gauge: Gauge


class CrownSettings(_Settings):
    """One step of the crown, knitted with the gauge of the body."""

    rows: _Count
    structure: Structure
    color: _ColorNumber = 1
    shaping: Shaping | None = None


class BeanieSettings(_Settings):
    """Everything needed for a pattern, as sizes of the whole fabric."""

    title: _Text
    construction: Construction
    layers: Literal[1, 2]
    width_mm: _Length
    stitch_multiple: _Count = 1
    seam_stitches_per_side: int = Field(default=0, ge=0, le=100)
    turn_up_mm: Decimal = Field(default=Decimal(0), ge=0, le=5000)
    crown_closing: CrownClosing | None = None
    colors: tuple[YarnColor, ...] = ()
    motif: MotifSettings | None = None
    cuff: CuffSettings | None = None
    body: BodySettings
    crown: tuple[CrownSettings, ...] = ()
    limits: ValidationLimits = ValidationLimits()
