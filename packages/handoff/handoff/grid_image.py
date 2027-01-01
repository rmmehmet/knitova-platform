"""Save a section as an image with exactly one pixel per stitch."""

from io import BytesIO

import numpy as np
from PIL import Image

from knit_engine.palette import Palette
from knit_engine.section import Section

_MAX_COLORS = 256


def section_png(section: Section, palette: Palette) -> bytes:
    """Return an indexed-colour PNG. The first knitted row is at the bottom."""
    if len(palette.colors) > _MAX_COLORS:
        raise ValueError("An indexed image cannot hold more than 256 colours.")

    image = Image.fromarray(np.array(section.display_rows(), dtype=np.uint8))
    image.putpalette(b"".join(bytes.fromhex(color.display_hex[1:]) for color in palette.colors))
    buffer = BytesIO()
    image.save(buffer, format="PNG", bits=8)
    return buffer.getvalue()
