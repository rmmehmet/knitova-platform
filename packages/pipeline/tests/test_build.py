import tomllib
from decimal import Decimal
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from numpy.typing import NDArray
from pydantic import ValidationError

from handoff.texts import Language
from knit_engine.finishing import Darts
from knit_engine.section import SectionKind
from pipeline.build import BuildResult, build_beanie
from pipeline.settings import BeanieSettings
from pipeline.texts import Problem, SettingsError

EXAMPLES = Path(__file__).parents[3] / "fixtures" / "example"


def example(name: str) -> dict[str, Any]:
    return tomllib.loads((EXAMPLES / name).read_text("utf-8"), parse_float=Decimal)


def two_colors() -> NDArray[np.uint8]:
    """A white square with a dark lower quarter."""
    pixels = np.full((100, 100, 3), 255, dtype=np.uint8)
    pixels[75:] = (20, 30, 60)
    return pixels


def build(data: dict[str, Any], pixels: NDArray[np.uint8] | None = None) -> BuildResult:
    return build_beanie(BeanieSettings.model_validate(data), pixels)


def problem_in(data: dict[str, Any], pixels: NDArray[np.uint8] | None = None) -> SettingsError:
    with pytest.raises(SettingsError) as caught:
        build(data, pixels)
    return caught.value


def test_plain_double_beanie_is_folded_in_the_middle() -> None:
    pattern = build(example("plain.toml")).pattern

    (body,) = pattern.sections
    assert (body.stitches, body.rows) == (160, 360)
    assert pattern.inner_layer_rows == 180
    assert pattern.turn_up_rows == 42
    assert pattern.crown_closing is None
    assert pattern.palette.colors[0].name == "Lacivert"


def test_double_beanie_always_has_two_equal_layers() -> None:
    data = example("plain.toml")
    data["body"]["height_mm"] = Decimal("601.7")  # 361 rows before rounding to pairs.

    pattern = build(data).pattern

    assert pattern.total_rows == 2 * pattern.inner_layer_rows


def test_crown_closing_is_passed_on() -> None:
    data = example("plain.toml") | {"crown_closing": {"kind": "darts", "count": 4, "height_mm": 90}}

    assert build(data).pattern.crown_closing == Darts(count=4, height_mm=Decimal(90))


def test_motif_beanie_has_all_sections() -> None:
    result = build(example("motif.toml"), two_colors())

    cuff, body, *crown = result.pattern.sections
    assert (cuff.stitches, cuff.rows) == (100, 18)
    assert (body.stitches, body.rows) == (100, 35)
    assert [section.stitches for section in crown] == [84, 68]
    assert result.pattern.inner_layer_rows == 0
    assert result.pattern.seam_stitches_per_side == 1
    assert {cell for row in cuff.cells for cell in row} == {1}
    assert body.cells[0] == (1,) * 100  # The dark part of the image is knitted first.
    assert body.cells[-1] == (0,) * 100


def test_motif_colours_are_named_in_the_chosen_language() -> None:
    settings = BeanieSettings.model_validate(example("motif.toml"))

    turkish = build_beanie(settings, two_colors()).pattern.palette.colors
    english = build_beanie(settings, two_colors(), Language.EN).pattern.palette.colors

    assert [color.name for color in turkish] == ["Renk 1", "Renk 2"]
    assert [color.name for color in english] == ["Colour 1", "Colour 2"]


def test_sizes_and_leftover_repeats_are_reported() -> None:
    data = example("motif.toml")
    data["body"]["height_mm"] = 150
    data["motif"]["stitches"] = 30

    result = build(data, two_colors())

    assert [size.kind for size in result.sizes] == [SectionKind.CUFF, SectionKind.BODY]
    body = result.sizes[1]
    assert body.width_difference_mm == Decimal(0)
    assert body.height_difference_mm == Decimal(0)
    assert (result.leftover_stitches, result.leftover_rows) == (10, 0)


def test_cuff_has_no_width_difference_because_the_body_sets_it() -> None:
    cuff = build(example("motif.toml"), two_colors()).sizes[0]

    assert cuff.width_mm == Decimal("454.55")
    assert cuff.width_difference_mm is None


def test_turn_up_uses_the_cuff_gauge_first() -> None:
    data = example("motif.toml") | {"turn_up_mm": 80}

    # The 60 mm cuff has 18 rows; 20 mm of the body has 5.6 rows.
    assert build(data, two_colors()).pattern.turn_up_rows == 24


@pytest.mark.parametrize("name", ["plain.toml", "motif.toml"])
def test_missing_colour_says_how_many_exist(name: str) -> None:
    data = example(name)
    if name == "plain.toml":
        data["body"]["color"] = 9
        error = problem_in(data)
        assert "1" in error.text(Language.TR)
    else:
        data["cuff"]["color"] = 9
        error = problem_in(data, two_colors())
        assert "2" in error.text(Language.TR)

    assert error.problem is Problem.COLOR_MISSING
    assert "9" in error.text(Language.EN)


def changed(name: str, **changes: Any) -> dict[str, Any]:
    return example(name) | changes


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"construction": "seamless", "seam_stitches_per_side": 1}, Problem.SEAMLESS_WITH_SEAM),
        ({"turn_up_mm": 300}, Problem.TURN_UP_TOO_LONG),
        ({"turn_up_mm": Decimal("0.1")}, Problem.TOO_SMALL),
        ({"width_mm": 1, "stitch_multiple": 4}, Problem.TOO_SMALL),
        ({"colors": []}, Problem.COLORS_OR_MOTIF),
        (
            {"colors": [{"name": "A", "display_hex": "#000000"}] * 2},
            Problem.DUPLICATE_COLOR,
        ),
        (
            {
                "cuff": {
                    "height_mm": 50,
                    "structure": {"kind": "plain"},
                    "gauge": {
                        "wales_per_10cm": 40,
                        "courses_per_10cm": 60,
                        "source": "estimated",
                    },
                }
            },
            Problem.LAYERS_WITH_PARTS,
        ),
        (
            {"crown": [{"rows": 2, "structure": {"kind": "plain"}}]},
            Problem.LAYERS_WITH_PARTS,
        ),
    ],
)
def test_settings_that_do_not_fit_together(changes: dict[str, Any], expected: Problem) -> None:
    assert problem_in(changed("plain.toml", **changes)).problem is expected


def test_huge_grid_is_refused() -> None:
    data = changed("plain.toml", width_mm=5000)
    data["body"] |= {
        "height_mm": 5000,
        "gauge": {"wales_per_10cm": 500, "courses_per_10cm": 500, "source": "estimated"},
    }

    assert problem_in(data).problem is Problem.TOO_LARGE


def test_crown_cannot_narrow_to_nothing() -> None:
    data = example("motif.toml")
    data["crown"][1]["shaping"]["stitch_change"] = -84

    assert problem_in(data, two_colors()).problem is Problem.CROWN_TOO_NARROW


def test_motif_replaces_the_colour_list() -> None:
    data = example("motif.toml") | {"colors": [{"name": "A", "display_hex": "#000000"}]}

    assert problem_in(data, two_colors()).problem is Problem.COLORS_OR_MOTIF


def test_body_colour_has_no_meaning_with_a_motif() -> None:
    data = example("motif.toml")
    data["body"]["color"] = 1

    assert problem_in(data, two_colors()).problem is Problem.BODY_COLOR_WITH_MOTIF


def test_centred_motif_must_fit() -> None:
    data = example("motif.toml")
    data["motif"] |= {"placement": "centered", "stitches": 60}

    assert problem_in(data, two_colors()).problem is Problem.MOTIF_TOO_LARGE


def test_every_problem_has_a_text_in_each_language() -> None:
    from pipeline.texts import COMMAND_TEXTS

    for language in Language:
        assert set(COMMAND_TEXTS[language].problems) == set(Problem)


def corrected(rows: list[str], colors: tuple[str, ...] = ("#FFFFFF", "#141E3C")) -> dict[str, Any]:
    data = example("motif.toml")
    data["motif"] |= {"stitches": 4, "grid": {"colors": colors, "rows": rows}}
    return data


def test_corrected_motif_appears_in_every_repeat() -> None:
    result = build(corrected(["0000", "0100", "0011"]), two_colors())

    body = result.pattern.sections[1]
    assert body.cells[0] == (0,) * body.stitches
    assert body.cells[1] == (0, 1, 0, 0) * (body.stitches // 4)
    assert body.cells[3 * 5 + 2] == (0, 0, 1, 1) * (body.stitches // 4)
    assert [color.display_hex for color in result.pattern.palette.colors] == ["#FFFFFF", "#141E3C"]


def test_result_has_the_motif_and_the_rows_the_image_would_need() -> None:
    result = build(corrected(["0000", "0100", "0011"]), two_colors())

    assert result.motif is not None
    assert result.motif.grid.cells == ((0, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 1))
    assert result.motif.image_rows == 6  # 4 stitches of a square image, 28 rows to 20 stitches.


def test_unchanged_correction_gives_the_same_pattern_as_the_image() -> None:
    data = example("motif.toml")
    first = build(data, two_colors())
    assert first.motif is not None
    grid = first.motif.grid
    data["motif"]["grid"] = {
        "colors": grid.colors_hex,
        "rows": ["".join(f"{cell:x}" for cell in row) for row in grid.cells],
    }

    assert build(data, two_colors()).pattern == first.pattern


@pytest.mark.parametrize(
    "rows",
    [["000"], ["00000"], ["0000", "000"], ["0002"], ["00 0"], ["00-1"], ["000٠"], ["000A"]],
)
def test_correction_that_does_not_fit_is_refused(rows: list[str]) -> None:
    assert problem_in(corrected(rows), two_colors()).problem is Problem.GRID_UNUSABLE


@pytest.mark.parametrize(
    ("rows", "colors"), [([], ("#FFFFFF",)), (["0000"], ()), (["0000"], ("white",))]
)
def test_incomplete_correction_is_refused(rows: list[str], colors: tuple[str, ...]) -> None:
    with pytest.raises(ValidationError):
        BeanieSettings.model_validate(corrected(rows, colors))


NAVY = {"color": "#141E3C", "name": "Lacivert yün", "yarn_reference": "LY-204"}


def with_yarns(*yarns: dict[str, str]) -> dict[str, Any]:
    data = example("motif.toml")
    data["motif"]["yarns"] = yarns
    return data


def test_motif_colors_take_their_yarns() -> None:
    white, navy = build(with_yarns(NAVY), two_colors()).pattern.palette.colors

    assert (white.name, white.display_hex, white.yarn_reference) == ("Renk 1", "#FFFFFF", None)
    assert (navy.name, navy.display_hex, navy.yarn_reference) == (
        "Lacivert yün",
        "#141E3C",
        "LY-204",
    )


def test_yarns_stay_with_their_color_when_the_order_changes() -> None:
    mostly_dark = two_colors()[::-1].copy()
    mostly_dark[:90] = (20, 30, 60)

    result = build(with_yarns(NAVY), mostly_dark)

    assert result.pattern.palette.colors[0].name == "Lacivert yün"
    assert result.motif is not None
    assert result.motif.yarns == (0, None)


def test_screen_color_of_a_yarn_moves_no_stitch() -> None:
    plain = build(example("motif.toml"), two_colors())
    changed = build(with_yarns({"color": "#FFFFFF", "display_hex": "#00aa00"}), two_colors())

    assert changed.pattern.palette.colors[0].display_hex == "#00AA00"
    assert changed.pattern.sections == plain.pattern.sections
    assert changed.motif is not None and plain.motif is not None
    assert changed.motif.grid == plain.motif.grid


@pytest.mark.parametrize(
    ("yarns", "problem"),
    [
        ([{"color": "#00FF00", "name": "Yeşil"}], Problem.YARNS_UNUSABLE),
        ([NAVY, NAVY | {"name": "Başka"}], Problem.YARNS_UNUSABLE),
        ([NAVY, {"color": "#FFFFFF", "name": "LACIVERT YÜN"}], Problem.DUPLICATE_YARN),
        ([NAVY | {"name": "Renk 1"}], Problem.DUPLICATE_YARN),
        # The same settings are also used for a package in the other language.
        ([NAVY | {"name": "Colour 1"}], Problem.DUPLICATE_YARN),
    ],
)
def test_yarns_that_do_not_fit_are_refused(yarns: list[dict[str, str]], problem: Problem) -> None:
    assert problem_in(with_yarns(*yarns), two_colors()).problem is problem
