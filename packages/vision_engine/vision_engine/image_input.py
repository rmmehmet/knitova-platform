"""Open untrusted image files safely."""

import hashlib
import re
from dataclasses import dataclass
from io import BytesIO

import numpy as np
from numpy.typing import NDArray
from PIL import Image, ImageOps

# Protective limits chosen for this product, not technical facts.
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000

_FORMATS = ("PNG", "JPEG")
_HEX_COLOR = re.compile(r"#[0-9A-Fa-f]{6}")
_TOO_MANY_PIXELS = f"The image has more than {MAX_PIXELS:,} pixels."


class ImageInputError(Exception):
    """The file cannot be used as an image."""


@dataclass(frozen=True)
class LoadedImage:
    """An upright RGB image and the SHA-256 hash of the original file."""

    pixels: NDArray[np.uint8]
    sha256: str


def load_image(data: bytes, background_hex: str | None = None) -> LoadedImage:
    """Decode a PNG or JPEG file.

    Args:
        data: The complete file.
        background_hex: Colour such as "#FFFFFF" shown behind transparent areas.

    Raises:
        ImageInputError: If the file is unsafe, damaged or not supported.
    """
    if not data:
        raise ImageInputError("The file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise ImageInputError("The file is larger than 20 MB.")
    if background_hex is not None and not _HEX_COLOR.fullmatch(background_hex):
        raise ImageInputError("The background must be a colour such as #FFFFFF.")

    try:
        with Image.open(BytesIO(data), formats=_FORMATS) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ImageInputError(_TOO_MANY_PIXELS)
            if image.mode.startswith(("I", "F")):
                raise ImageInputError("Images with more than 8 bits per colour are not supported.")
            upright = ImageOps.exif_transpose(image)
            rgb = _without_transparency(upright, background_hex)
    except Image.DecompressionBombError as error:
        raise ImageInputError(_TOO_MANY_PIXELS) from error
    except (OSError, SyntaxError, ValueError) as error:
        raise ImageInputError("The file is not a readable PNG or JPEG image.") from error

    pixels = np.array(rgb, dtype=np.uint8)
    pixels.setflags(write=False)
    return LoadedImage(pixels=pixels, sha256=hashlib.sha256(data).hexdigest())


def _without_transparency(image: Image.Image, background_hex: str | None) -> Image.Image:
    if not image.has_transparency_data:
        return image.convert("RGB")
    rgba = image.convert("RGBA")
    if np.asarray(rgba.getchannel("A")).min() == 255:
        return rgba.convert("RGB")
    if background_hex is None:
        raise ImageInputError("The image has transparent areas. Choose a background colour.")
    background = Image.new("RGBA", rgba.size, background_hex)
    return Image.alpha_composite(background, rgba).convert("RGB")
