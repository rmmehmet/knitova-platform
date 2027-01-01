"""What a language model must return, whichever provider runs it."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict


class Field(StrEnum):
    """The settings that a description can state."""

    LAYERS = "layers"
    CONSTRUCTION = "construction"
    WIDTH = "width_mm"
    HEIGHT = "height_mm"
    TURN_UP = "turn_up_mm"
    STRUCTURE = "structure"
    COLOR = "color"
    GAUGE = "gauge"


class _Raw(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class _Quoted(_Raw):
    """`quote` holds the words of the description that state the value."""

    quote: str


class RawLayers(_Quoted):
    value: Literal[1, 2]


class RawConstruction(_Quoted):
    value: Literal["flat_seamed", "seamless"]


class RawLength(_Quoted):
    millimetres: float


class RawSize(RawLength):
    measured_on: Literal["finished", "fabric", "unclear"]


class RawStructure(_Quoted):
    kind: Literal["plain", "rib"]
    knit: int | None = None
    purl: int | None = None


class RawColor(_Quoted):
    name: str
    display_hex: str


class RawGauge(_Quoted):
    stitches_per_10cm: float
    rows_per_10cm: float


class RawReading(_Raw):
    """Values as the description states them, before any check. None means not stated."""

    layers: RawLayers | None = None
    construction: RawConstruction | None = None
    width: RawSize | None = None
    height: RawSize | None = None
    turn_up: RawLength | None = None
    structure: RawStructure | None = None
    color: RawColor | None = None
    gauge: RawGauge | None = None
    conflicts: list[Field] = []
    other_wishes: list[str] = []


@dataclass(frozen=True)
class Answer:
    reading: RawReading
    model: str
    input_tokens: int
    output_tokens: int


class ProviderError(Exception):
    """The description could not be read. The message never holds the description."""


class ProviderUnavailableError(ProviderError):
    """No usable connection: offline, too slow, a wrong key, or a limit of the provider."""


class ProviderRefusedError(ProviderError):
    """The provider declined to answer."""


class InvalidReadingError(ProviderError):
    """The answer does not have the agreed structure."""


ProviderName = Literal["claude", "local"]


class LanguageProvider(Protocol):
    name: ProviderName
    """Tells people where their description goes."""

    def read(self, description: str) -> Answer:
        """Read one description, or raise a ProviderError."""
        ...
