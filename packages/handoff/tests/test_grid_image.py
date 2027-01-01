from io import BytesIO

import numpy as np
import pytest
from handoff_samples import make_body, make_palette
from PIL import Image

from handoff.grid_image import section_png
from knit_engine.palette import Palette, YarnColor


def test_one_pixel_per_stitch_with_the_first_row_at_the_bottom() -> None:
    section = make_body(((0, 1, 1), (0, 0, 1)))

    image = Image.open(BytesIO(section_png(section, make_palette())))

    assert image.format == "PNG"
    assert image.mode == "P"
    assert image.size == (3, 2)
    assert np.asarray(image).tolist() == [[0, 0, 1], [0, 1, 1]]


def test_image_palette_matches_the_yarn_colours() -> None:
    image = Image.open(BytesIO(section_png(make_body(((0, 1),)), make_palette())))

    palette = image.getpalette()

    assert palette is not None
    assert palette[:6] == [0x1A, 0x2B, 0x3C, 0xF5, 0xF2, 0xED]


def test_rejects_more_colours_than_an_indexed_image_can_hold() -> None:
    palette = Palette(
        colors=tuple(YarnColor(name=f"Yarn {i}", display_hex=f"#{i:06X}") for i in range(257))
    )

    with pytest.raises(ValueError, match="256"):
        section_png(make_body(((0, 1),)), palette)
