from decimal import Decimal

import numpy as np
import pytest
from numpy.typing import NDArray

from knit_engine.artwork import artwork_to_grid, match_colors, rows_for_artwork
from knit_engine.errors import DimensionError
from knit_engine.gauge import Gauge, ValueSource

Pixels = NDArray[np.uint8]

GAUGE = Gauge(
    wales_per_10cm=Decimal(20),
    courses_per_10cm=Decimal(28),
    source=ValueSource.USER_CONFIRMED,
)


def white(height: int, width: int) -> Pixels:
    return np.full((height, width, 3), 255, dtype=np.uint8)


def letter_l() -> Pixels:
    pixels = white(40, 40)
    pixels[:, :10] = 0
    pixels[30:, :] = 0
    return pixels


def test_rows_keep_the_real_proportions() -> None:
    assert rows_for_artwork(300, 300, stitches=20, gauge=GAUGE) == 28


def test_motif_too_flat_for_one_row_is_an_error() -> None:
    with pytest.raises(DimensionError):
        rows_for_artwork(1000, 1, stitches=20, gauge=GAUGE)


def test_image_bottom_is_knitted_first_and_is_not_mirrored() -> None:
    grid = artwork_to_grid(letter_l(), stitches=4, rows=4, max_colors=2)

    assert grid.colors_hex == ("#FFFFFF", "#000000")
    assert grid.cells == ((1, 1, 1, 1), (1, 0, 0, 0), (1, 0, 0, 0), (1, 0, 0, 0))


def test_returns_only_colours_that_exist() -> None:
    pixels = white(20, 20)
    pixels[:, :5] = (26, 43, 60)

    grid = artwork_to_grid(pixels, stitches=4, rows=4, max_colors=4)

    assert grid.colors_hex == ("#FFFFFF", "#1A2B3C")


def test_soft_edges_do_not_add_a_colour() -> None:
    pixels = white(40, 40)
    pixels[:, :19] = 0
    pixels[:, 19] = 85
    pixels[:, 20] = 170

    grid = artwork_to_grid(pixels, stitches=8, rows=2, max_colors=2)

    assert grid.cells == ((0, 0, 0, 0, 1, 1, 1, 1),) * 2
    assert grid.colors_hex == ("#000000", "#FFFFFF")


def test_small_distinct_colour_is_kept() -> None:
    pixels = white(100, 100)
    pixels[:, :40] = (26, 43, 60)
    pixels[40:50, 60:70] = (200, 0, 0)

    grid = artwork_to_grid(pixels, stitches=10, rows=10, max_colors=3)

    assert grid.colors_hex == ("#FFFFFF", "#1A2B3C", "#C80000")
    assert sum(row.count(2) for row in grid.cells) == 1


def test_noise_does_not_change_the_motif() -> None:
    clean = letter_l()
    noise = np.random.default_rng(1).integers(-12, 13, clean.shape)
    noisy = np.clip(clean.astype(np.int64) + noise, 0, 255).astype(np.uint8)

    assert (
        artwork_to_grid(noisy, 8, 8, max_colors=2).cells
        == artwork_to_grid(clean, 8, 8, max_colors=2).cells
    )


def test_more_stitches_than_pixels() -> None:
    pixels = white(4, 4)
    pixels[:, :2] = 0

    grid = artwork_to_grid(pixels, stitches=10, rows=10, max_colors=2)

    assert grid.cells == ((0,) * 5 + (1,) * 5,) * 10


def test_same_input_gives_the_same_result() -> None:
    pixels = np.random.default_rng(2).integers(0, 256, (60, 60, 3), dtype=np.uint8)

    first = artwork_to_grid(pixels, 20, 20, max_colors=5)

    assert artwork_to_grid(pixels, 20, 20, max_colors=5) == first
    assert len(first.colors_hex) == 5


@pytest.mark.parametrize(
    ("stitches", "rows", "max_colors"), [(0, 4, 2), (4, 0, 2), (4, 4, 0), (-1, 4, 2)]
)
def test_rejects_impossible_settings(stitches: int, rows: int, max_colors: int) -> None:
    with pytest.raises(ValueError, match="at least 1"):
        artwork_to_grid(white(4, 4), stitches, rows, max_colors)


def test_rejects_pixels_that_are_not_rgb() -> None:
    with pytest.raises(ValueError, match="RGB"):
        artwork_to_grid(np.zeros((4, 4), dtype=np.uint8), 4, 4, max_colors=2)


def test_colors_are_matched_to_the_nearest_one() -> None:
    assert match_colors(["#1B2A49", "#F4F1EA"], ["#F3F0E8", "#1C2A48", "#B3202A"]) == (1, 0)


def test_a_color_without_a_similar_one_is_not_matched() -> None:
    assert match_colors(["#338855"], ["#F3F0E8", "#1C2A48"]) == (None,)
    assert match_colors([], ["#F3F0E8"]) == ()
