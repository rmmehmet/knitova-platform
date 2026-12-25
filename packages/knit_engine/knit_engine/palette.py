"""Yarn colours used by a pattern."""

from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

_Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
_HexColor = Annotated[str, StringConstraints(to_upper=True, pattern=r"^#[0-9A-Fa-f]{6}$")]


class YarnColor(BaseModel):
    """A colour on screen, optionally linked to a real yarn."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: _Name
    display_hex: _HexColor
    yarn_reference: str | None = None


class Palette(BaseModel):
    """The colours of a pattern. A cell value is a position in this list."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    colors: tuple[YarnColor, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _names_are_unique(self) -> Self:
        names = [color.name.casefold() for color in self.colors]
        if len(set(names)) != len(names):
            raise ValueError("Colour names must be unique.")
        return self
