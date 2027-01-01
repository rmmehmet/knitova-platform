"""Cut one motif out of a photo, as an image for the design."""

from io import BytesIO

import cv2
import numpy as np
from PIL import Image

from vision_engine.beanie_shape import Crown, PhotoAnalysisError, Pixels, Region, crop, upright

_MIN_SIDE_PIXELS = 20
_LONGEST_SIDE_PIXELS = 500  # Enough for the widest motif, and always below 1 MB.


def motif_png(pixels: Pixels, region: Region, crown: Crown = "up") -> bytes:
    """The marked rectangle, upright, with the shadows between the stitches smoothed.

    Colours are not chosen here: the Knit Engine gives each stitch its colour later, and the
    user corrects the result.

    Raises:
        PhotoAnalysisError: If the marked part is too small.
    """
    part, _ = crop(pixels, region)
    if min(part.shape[:2]) < _MIN_SIDE_PIXELS:
        raise PhotoAnalysisError("The marked part is too small.")
    turned = upright(part, crown)
    scale = min(1.0, _LONGEST_SIDE_PIXELS / max(turned.shape[:2]))
    if scale < 1:
        size = (
            max(1, round(turned.shape[1] * scale)),
            max(1, round(turned.shape[0] * scale)),
        )
        turned = np.asarray(cv2.resize(turned, size, interpolation=cv2.INTER_AREA), np.uint8)
    # A median keeps the edges of the motif, unlike a blur.
    window = max(3, round(min(turned.shape[:2]) * 0.015)) | 1
    buffer = BytesIO()
    Image.fromarray(np.asarray(cv2.medianBlur(turned, window), np.uint8)).save(buffer, "PNG")
    return buffer.getvalue()
