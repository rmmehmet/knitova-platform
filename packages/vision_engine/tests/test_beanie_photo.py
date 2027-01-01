import cv2
import numpy as np
import pytest
from photo_samples import beanie_photo

from vision_engine.beanie_photo import PhotoNote, analyse_beanie_photo

# The drawn beanie is 600 pixels wide, so 200 mm give 3 pixels for each millimetre.
WIDTH_MM = 200


def test_sizes() -> None:
    found = analyse_beanie_photo(beanie_photo(), WIDTH_MM)
    assert found.height_mm == pytest.approx(650 / 3, rel=0.02)
    assert found.turn_up_mm == pytest.approx(220 / 3, rel=0.03)
    assert found.notes == ()


@pytest.mark.parametrize(("columns", "rows"), [(47, 68), (38, 52), (30, 60)])
def test_density(columns: float, rows: float) -> None:
    photo = beanie_photo(column_px=300 / columns, row_px=300 / rows)
    found = analyse_beanie_photo(photo, WIDTH_MM)
    assert found.columns_per_10cm == pytest.approx(columns, rel=0.03)
    assert found.rows_per_10cm == pytest.approx(rows, rel=0.03)


def test_density_without_a_turn_up() -> None:
    found = analyse_beanie_photo(beanie_photo(turn_up=False, column_px=7, row_px=5), WIDTH_MM)
    assert (found.turn_up_mm, found.notes) == (None, (PhotoNote.NO_TURN_UP,))
    assert found.columns_per_10cm == pytest.approx(300 / 7, rel=0.03)


def test_fabric_that_cannot_be_read() -> None:
    unclear = (PhotoNote.COLUMNS_UNCLEAR, PhotoNote.ROWS_UNCLEAR)
    sharp = beanie_photo(column_px=7, row_px=5)
    blurred = np.asarray(cv2.GaussianBlur(sharp, (0, 0), 9), np.uint8)
    small = np.asarray(cv2.resize(sharp, (180, 180), interpolation=cv2.INTER_AREA), np.uint8)
    for photo in (blurred, small):
        found = analyse_beanie_photo(photo, WIDTH_MM)
        assert (found.columns_per_10cm, found.rows_per_10cm) == (None, None)
        assert set(unclear) <= set(found.notes)


def test_a_beanie_that_is_cut_off_has_no_sizes() -> None:
    found = analyse_beanie_photo(beanie_photo()[:, 200:], WIDTH_MM)
    assert found.notes == (PhotoNote.CUT_OFF,)
    assert found.height_mm is None and found.columns_per_10cm is None
    assert found.shape.color_hex


@pytest.mark.parametrize("width", [0, -1, float("nan")])
def test_the_width_must_be_a_size(width: float) -> None:
    with pytest.raises(ValueError, match="greater"):
        analyse_beanie_photo(beanie_photo(), width)
