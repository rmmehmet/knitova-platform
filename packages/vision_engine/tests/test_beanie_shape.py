import numpy as np
import pytest
from photo_samples import add_beanie, beanie_photo

from vision_engine.beanie_shape import Crown, PhotoAnalysisError, Region, find_beanie


@pytest.mark.parametrize("background", [(225, 222, 215), (20, 20, 22)])
def test_outline_turn_up_and_color(background: tuple[int, int, int]) -> None:
    shape = find_beanie(beanie_photo(background=background, color=(180, 60, 60)))
    assert shape.width == pytest.approx(600, rel=0.02)
    assert shape.height == pytest.approx(650, rel=0.02)
    assert shape.fold_y is not None
    assert shape.fold_y - shape.top == pytest.approx(430, abs=7)
    assert not shape.is_cut_off
    found = [int(shape.color_hex[i : i + 2], 16) for i in (1, 3, 5)]
    assert np.abs(np.array(found) - (180, 60, 60)).max() <= 5


def test_without_a_turn_up() -> None:
    shape = find_beanie(beanie_photo(turn_up=False))
    assert (shape.fold_y, shape.fold_line) == (None, None)


@pytest.mark.parametrize(("crown", "turns"), [("right", 3), ("down", 2), ("left", 1)])
def test_a_beanie_that_lies_sideways(crown: Crown, turns: int) -> None:
    photo = beanie_photo(photo_size=(900, 1000))
    upright = find_beanie(photo)
    shape = find_beanie(np.rot90(photo, turns), crown=crown)
    assert (shape.width, shape.height, shape.fold_y) == (
        upright.width,
        upright.height,
        upright.fold_y,
    )
    # The outline belongs to the photo as it was given.
    rows, columns = np.nonzero(np.rot90(upright.mask, turns))
    x, y = np.array(shape.outline).T
    assert (x.min(), x.max()) == pytest.approx((columns.min(), columns.max()), abs=4)
    assert (y.min(), y.max()) == pytest.approx((rows.min(), rows.max()), abs=4)


def test_a_marked_beanie_among_others() -> None:
    photo = beanie_photo(photo_size=(900, 1700))
    add_beanie(photo, (190, 50, 50), at=(900, 120))
    with pytest.raises(PhotoAnalysisError, match="more than one"):
        find_beanie(photo)
    shape = find_beanie(photo, Region(860, 80, 1560, 820))
    assert shape.width == pytest.approx(600, rel=0.02)
    assert shape.color_hex.startswith(("#B", "#C"))
    assert min(x for x, _ in shape.outline) == pytest.approx(900, abs=8)
    assert not shape.is_cut_off


def test_a_beanie_at_the_edge_of_the_photo() -> None:
    photo = beanie_photo()[:, 200:]
    assert find_beanie(photo).is_cut_off


@pytest.mark.parametrize(
    "photo",
    [
        np.full((400, 400, 3), 200, np.uint8),
        beanie_photo(background=(44, 72, 128)),
        np.zeros((40, 40, 3), np.uint8),
    ],
)
def test_photos_without_a_clear_beanie(photo: np.ndarray) -> None:
    with pytest.raises(PhotoAnalysisError):
        find_beanie(photo)


def test_a_region_outside_the_photo() -> None:
    with pytest.raises(ValueError, match="inside"):
        find_beanie(beanie_photo(), Region(0, 0, 901, 900))


def test_the_same_photo_gives_the_same_result() -> None:
    first, second = find_beanie(beanie_photo()), find_beanie(beanie_photo())
    assert first.outline == second.outline
    assert np.array_equal(first.mask, second.mask)
