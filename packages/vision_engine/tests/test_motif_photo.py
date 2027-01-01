from io import BytesIO

import numpy as np
import pytest
from photo_samples import fabric
from PIL import Image

from vision_engine.beanie_shape import PhotoAnalysisError, Region
from vision_engine.motif_photo import motif_png


def knitted_motif() -> np.ndarray:
    """A light diamond on dark fabric, 600 by 600 pixels, with a marked arrow at the top."""
    dark = fabric((600, 600), 12, 8, (30, 45, 90))
    light = fabric((600, 600), 12, 8, (215, 205, 190))
    y, x = np.mgrid[:600, :600]
    inside = (np.abs(x - 300) + np.abs(y - 330) < 200) | ((y < 60) & (x < 120))
    return np.where(inside[:, :, None], light, dark)


def opened(data: bytes) -> np.ndarray:
    return np.asarray(Image.open(BytesIO(data)).convert("RGB")).astype(int)


def test_the_motif_keeps_its_place_and_colors() -> None:
    photo = np.full((800, 900, 3), 255, np.uint8)
    photo[100:700, 200:800] = knitted_motif()
    image = opened(motif_png(photo, Region(200, 100, 800, 700)))
    assert image.shape == (500, 500, 3)
    assert np.abs(image[275, 250] - (215, 205, 190)).max() < 30
    assert np.abs(image[450, 40] - (30, 45, 90)).max() < 30
    assert image[20, 20].min() > 150  # The mark at the top left.


def test_a_motif_that_lies_sideways() -> None:
    lying = np.ascontiguousarray(np.rot90(knitted_motif(), 3))
    image = opened(motif_png(lying, Region(0, 0, 600, 600), "right"))
    assert image[20, 20].min() > 150


def test_the_file_is_small_enough_for_a_design() -> None:
    noise = np.random.default_rng(1).integers(0, 255, (3000, 3000, 3), np.uint8)
    assert len(motif_png(noise, Region(0, 0, 3000, 3000))) < 1024 * 1024


def test_a_part_that_is_too_small() -> None:
    with pytest.raises(PhotoAnalysisError):
        motif_png(knitted_motif(), Region(0, 0, 10, 200))
