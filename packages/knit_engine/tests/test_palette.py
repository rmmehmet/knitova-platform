import pytest
from pydantic import ValidationError

from knit_engine.palette import Palette, YarnColor


def test_display_colour_is_stored_in_upper_case() -> None:
    assert YarnColor(name="Navy", display_hex="#1a2b3c").display_hex == "#1A2B3C"


@pytest.mark.parametrize("value", ["red", "#12345", "#1234567", "#GGGGGG", ""])
def test_rejects_invalid_display_colour(value: str) -> None:
    with pytest.raises(ValidationError, match="display_hex"):
        YarnColor(name="Navy", display_hex=value)


@pytest.mark.parametrize("name", ["", "   "])
def test_rejects_blank_name(name: str) -> None:
    with pytest.raises(ValidationError, match="name"):
        YarnColor(name=name, display_hex="#1A2B3C")


def test_palette_needs_a_colour() -> None:
    with pytest.raises(ValidationError, match="colors"):
        Palette(colors=())


def test_palette_names_are_unique_ignoring_case() -> None:
    with pytest.raises(ValidationError, match="unique"):
        Palette(
            colors=(
                YarnColor(name="Red", display_hex="#FF0000"),
                YarnColor(name="red", display_hex="#CC0000"),
            )
        )
