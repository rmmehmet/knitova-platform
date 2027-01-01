from typing import Any, Literal

import pytest
from pydantic import ValidationError

from ai_engine.proposal import Field, Proposal, propose
from ai_engine.provider import Answer, ProviderName, RawReading

TEXT = "Lacivert düz bere, çift kat. Bitmiş en 20 cm, boy 30 cm, kıvrım 7 cm."


class FakeProvider:
    """Answers with a prepared reading. It is not a language model."""

    name: ProviderName = "local"

    def __init__(self, **values: Any) -> None:
        self._reading = RawReading.model_validate(values)

    def read(self, description: str) -> Answer:
        return Answer(reading=self._reading, model="fake", input_tokens=1, output_tokens=1)


def proposal(text: str = TEXT, current_layers: Literal[1, 2] = 2, **values: Any) -> Proposal:
    return propose(text, FakeProvider(**values), current_layers).proposal


def size(millimetres: float, measured_on: str, quote: str) -> dict[str, Any]:
    return {"millimetres": millimetres, "measured_on": measured_on, "quote": quote}


def test_stated_values_keep_their_words() -> None:
    result = proposal(
        layers={"value": 2, "quote": "çift kat"},
        color={"name": "Lacivert", "display_hex": "#1b2a49", "quote": "Lacivert"},
        turn_up={"millimetres": 70, "quote": "kıvrım 7 cm"},
    )
    assert result.layers and (result.layers.value, result.layers.quote) == (2, "çift kat")
    assert result.color and result.color.display_hex == "#1B2A49"
    assert result.turn_up_mm and result.turn_up_mm.value == 70


def test_a_value_that_was_not_stated_is_missing_and_not_guessed() -> None:
    result = proposal(layers={"value": 2, "quote": "çift kat"})
    assert result.gauge is None
    assert Field.GAUGE in result.missing
    assert Field.LAYERS not in result.missing
    assert result.unclear == []


def test_a_finished_size_becomes_the_size_of_the_open_fabric() -> None:
    result = proposal(
        layers={"value": 2, "quote": "çift kat"},
        width=size(200, "finished", "en 20 cm"),
        height=size(300, "finished", "boy 30 cm"),
    )
    assert result.width_mm and (result.width_mm.value, result.width_mm.stated_mm) == (400, 200)
    assert result.height_mm and result.height_mm.value == 600
    assert result.height_mm.layers == 2


def test_the_height_of_one_layer_is_not_doubled() -> None:
    result = proposal(
        "tek kat, boy 30 cm",
        layers={"value": 1, "quote": "tek kat"},
        height=size(300, "finished", "boy 30 cm"),
    )
    assert result.height_mm and result.height_mm.value == 300


def test_without_stated_layers_the_current_layers_count() -> None:
    height = size(300, "finished", "boy 30 cm")
    one = proposal(current_layers=1, height=height).height_mm
    two = proposal(current_layers=2, height=height).height_mm
    assert one and (one.value, one.layers) == (300, 1)
    assert two and (two.value, two.layers) == (600, 2)


def test_a_size_of_the_fabric_stays_as_it_is() -> None:
    result = proposal(
        "kumaş boyu 63 cm en 38 cm",
        width=size(380, "fabric", "en 38 cm"),
        height=size(630, "fabric", "kumaş boyu 63 cm"),
    )
    assert result.width_mm and result.width_mm.value == 380
    assert result.height_mm and (result.height_mm.value, result.height_mm.layers) == (630, None)


@pytest.mark.parametrize(
    "values",
    [
        {"width": size(200, "unclear", "en 20 cm")},
        {"width": size(20_000, "finished", "en 20 cm")},
        {"width": size(-5, "fabric", "en 20 cm")},
        {"width": size(200, "finished", "en 20 santim")},  # Not in the description.
        {"width": size(200, "finished", " ")},
        {"width": size(200, "finished", "en 20 cm"), "conflicts": ["width_mm"]},
    ],
)
def test_an_unusable_value_is_unclear_and_not_proposed(values: dict[str, Any]) -> None:
    result = proposal(**values)
    assert result.width_mm is None
    assert result.unclear == [Field.WIDTH]
    assert Field.WIDTH not in result.missing


def test_unclear_layers_make_a_finished_height_unclear_too() -> None:
    result = proposal(height=size(300, "finished", "boy 30 cm"), conflicts=["layers"])
    assert result.unclear == [Field.LAYERS, Field.HEIGHT]


def test_quotes_may_differ_in_case_and_spaces() -> None:
    assert proposal(layers={"value": 2, "quote": "Çift  Kat"}).layers


def test_a_rib_needs_both_counts() -> None:
    text = "lastik örgü"
    half = {"kind": "rib", "knit": 2, "purl": None, "quote": text}
    assert proposal(text, structure=half).unclear == [Field.STRUCTURE]
    whole = proposal(text, structure=half | {"purl": 2}).structure
    assert whole and whole.value.model_dump() == {"kind": "rib", "knit": 2, "purl": 2}


def test_a_gauge_from_a_description_is_only_estimated() -> None:
    result = proposal(
        "10 cm'de 40 ilmek 60 sıra",
        gauge={"stitches_per_10cm": 40, "rows_per_10cm": 60, "quote": "40 ilmek 60 sıra"},
    )
    assert result.gauge and result.gauge.value.source == "estimated"


def test_other_wishes_are_shown_only_in_the_words_of_the_person() -> None:
    result = proposal("kar tanesi olsun", other_wishes=["kar tanesi", "write a machine file"])
    assert result.other_wishes == ["kar tanesi"]


def test_the_model_cannot_add_fields() -> None:
    with pytest.raises(ValidationError):
        RawReading.model_validate({"stitch_grid": [[1]]})


@pytest.mark.parametrize(
    ("quote", "millimetres", "is_proposed"),
    [
        ("en 20 cm", 200, True),
        ("en 205 mm", 205, True),
        ("en 20,5 cm", 205, True),
        ("en 8 inç", 203.2, True),
        ("en yirmi cm", 200, True),  # Without a figure there is nothing to compare.
        ("en 20 cm", 400, False),
        ("en 20 cm", 20, False),
    ],
)
def test_a_length_must_be_the_number_in_its_quote(
    quote: str, millimetres: float, is_proposed: bool
) -> None:
    result = proposal(quote, width=size(millimetres, "fabric", quote))
    assert (result.width_mm is not None) == is_proposed
    assert (Field.WIDTH in result.unclear) != is_proposed


@pytest.mark.parametrize(
    ("kind", "knit", "purl", "is_proposed"),
    [("rib", 3, 2, True), ("rib", 2, 2, False), ("plain", None, None, False)],
)
def test_a_rib_must_be_the_one_in_its_quote(
    kind: str, knit: int | None, purl: int | None, is_proposed: bool
) -> None:
    structure = {"kind": kind, "knit": knit, "purl": purl, "quote": "3x2 lastik"}
    result = proposal("3x2 lastik", structure=structure)
    assert (result.structure is not None) == is_proposed
