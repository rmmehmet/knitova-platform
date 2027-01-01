"""Checks a reading and turns it into a proposal. Nothing here is confirmed by the user."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, TypeAdapter, ValidationError
from pydantic import Field as Limits

from ai_engine.provider import Answer, Field, LanguageProvider, RawReading, RawSize, RawStructure

__all__ = ["Field", "Proposal", "Result", "propose"]

# The same limits as the settings file. They catch typing errors and are not machine limits.
_Length = Annotated[float, Limits(gt=0, le=5000)]
_Density = Annotated[float, Limits(gt=0, le=500)]
_Count = Annotated[int, Limits(ge=1, le=5000)]
_Hex = Annotated[str, StringConstraints(pattern=r"^#[0-9A-Fa-f]{6}$", to_upper=True)]
_ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class _Proposed(_Model):
    """`quote` holds the words of the description that the value is based on."""

    quote: str


class ProposedLayers(_Proposed):
    value: Literal[1, 2]


class ProposedConstruction(_Proposed):
    value: Literal["flat_seamed", "seamless"]


class ProposedSize(_Proposed):
    """A size of the open fabric, as the design settings need it.

    `layers` is set when the size was calculated for that number of layers.
    """

    value: _Length
    stated_mm: float
    measured_on: Literal["finished", "fabric"]
    layers: Literal[1, 2] | None = None


class ProposedTurnUp(_Proposed):
    value: Annotated[float, Limits(ge=0, le=5000)]


class PlainStructure(_Model):
    kind: Literal["plain"] = "plain"


class RibStructure(_Model):
    kind: Literal["rib"] = "rib"
    knit: _Count
    purl: _Count


class ProposedStructure(_Proposed):
    value: PlainStructure | RibStructure


class ProposedColor(_Proposed):
    """`display_hex` is the model's idea of the colour name, for the screen only."""

    name: _ShortText
    display_hex: _Hex


class EstimatedGauge(_Model):
    wales_per_10cm: _Density
    courses_per_10cm: _Density
    source: Literal["estimated"] = "estimated"


class ProposedGauge(_Proposed):
    value: EstimatedGauge


class Proposal(_Model):
    """Every value is an estimate until the user accepts it."""

    layers: ProposedLayers | None
    construction: ProposedConstruction | None
    width_mm: ProposedSize | None
    height_mm: ProposedSize | None
    turn_up_mm: ProposedTurnUp | None
    structure: ProposedStructure | None
    color: ProposedColor | None
    gauge: ProposedGauge | None
    missing: list[Field]
    """Not stated in the description."""
    unclear: list[Field]
    """Stated, but contradictory, ambiguous or impossible."""
    other_wishes: list[str]
    """Words of the description that no setting covers."""


@dataclass(frozen=True)
class Result:
    proposal: Proposal
    answer: Answer


def propose(description: str, provider: LanguageProvider, current_layers: Literal[1, 2]) -> Result:
    """Read a description. `current_layers` counts when the description states no layers."""
    answer = provider.read(description)
    return Result(_check(description, answer.reading, current_layers), answer)


def _check(description: str, reading: RawReading, current_layers: Literal[1, 2]) -> Proposal:
    text = _plain(description)
    missing: list[Field] = []
    unclear: list[Field] = []

    def is_quote(words: str) -> bool:
        return bool(_plain(words)) and _plain(words) in text

    def take[Raw: BaseModel, Value](
        field: Field, raw: Raw | None, build: Callable[[Raw], Value | None]
    ) -> Value | None:
        """Build a value. Without proof in the description it is not proposed."""
        if field in reading.conflicts:
            unclear.append(field)
            return None
        if raw is None:
            missing.append(field)
            return None
        value = None
        if is_quote(getattr(raw, "quote", "")):
            try:
                value = build(raw)
            except ValidationError:
                value = None
        if value is None:
            unclear.append(field)
        return value

    layers = take(
        Field.LAYERS, reading.layers, lambda raw: ProposedLayers(value=raw.value, quote=raw.quote)
    )
    construction = take(
        Field.CONSTRUCTION,
        reading.construction,
        lambda raw: ProposedConstruction(value=raw.value, quote=raw.quote),
    )
    # The open fabric goes round the head once, so it is twice as wide as the flat beanie.
    width = take(Field.WIDTH, reading.width, lambda raw: _size(raw, 2))
    used = layers.value if layers else current_layers

    def height_of(raw: RawSize) -> ProposedSize | None:
        if raw.measured_on == "finished" and Field.LAYERS in unclear:
            return None
        return _size(raw, used, used)

    return Proposal(
        layers=layers,
        construction=construction,
        width_mm=width,
        height_mm=take(Field.HEIGHT, reading.height, height_of),
        turn_up_mm=take(
            Field.TURN_UP,
            reading.turn_up,
            lambda raw: (
                ProposedTurnUp(value=raw.millimetres, quote=raw.quote)
                if _states_length(raw.quote, raw.millimetres)
                else None
            ),
        ),
        structure=take(
            Field.STRUCTURE,
            reading.structure,
            _structure,
        ),
        color=take(
            Field.COLOR,
            reading.color,
            lambda raw: ProposedColor(name=raw.name, display_hex=raw.display_hex, quote=raw.quote),
        ),
        gauge=take(
            Field.GAUGE,
            reading.gauge,
            lambda raw: ProposedGauge(
                value=EstimatedGauge(
                    wales_per_10cm=raw.stitches_per_10cm, courses_per_10cm=raw.rows_per_10cm
                ),
                quote=raw.quote,
            ),
        ),
        missing=missing,
        unclear=unclear,
        other_wishes=[words for words in reading.other_wishes if is_quote(words)],
    )


_STRUCTURE: TypeAdapter[PlainStructure | RibStructure] = TypeAdapter(PlainStructure | RibStructure)


def _structure(raw: RawStructure) -> ProposedStructure | None:
    stated = re.search(r"(\d+)\s*[x×*/]\s*(\d+)", raw.quote.lower())
    if stated and (raw.knit, raw.purl) != (int(stated[1]), int(stated[2])):
        return None
    shape = {"kind": "rib", "knit": raw.knit, "purl": raw.purl}
    value = _STRUCTURE.validate_python(shape if raw.kind == "rib" else {"kind": "plain"})
    return ProposedStructure(value=value, quote=raw.quote)


_UNITS_MM = {"mm": 1, "milim": 1, "cm": 10, "santim": 10, "in": 25.4, "m": 1000}


def _states_length(quote: str, millimetres: float) -> bool:
    """Whether the quoted figure is this length. Number words cannot be compared."""
    units = "|".join(_UNITS_MM)
    figures = re.findall(rf"(\d+(?:[.,]\d+)?)\s*({units})?", quote.casefold())
    return not figures or any(
        abs(float(figure.replace(",", ".")) * factor - millimetres) < 0.5
        for figure, unit in figures
        for factor in ([_UNITS_MM[unit]] if unit else _UNITS_MM.values())
    )


def _size(raw: RawSize, times: int, layers: Literal[1, 2] | None = None) -> ProposedSize | None:
    """The size of the open fabric. An unclear size gives None."""
    if raw.measured_on == "unclear" or not _states_length(raw.quote, raw.millimetres):
        return None
    finished = raw.measured_on == "finished"
    return ProposedSize(
        value=raw.millimetres * times if finished else raw.millimetres,
        stated_mm=raw.millimetres,
        measured_on=raw.measured_on,
        layers=layers if finished else None,
        quote=raw.quote,
    )


def _plain(text: str) -> str:
    return " ".join(text.casefold().split())
