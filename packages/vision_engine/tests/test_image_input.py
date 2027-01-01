import hashlib
from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from vision_engine.image_input import MAX_FILE_BYTES, ImageInputError, load_image

RED = (255, 0, 0)
BLUE = (0, 0, 255)


def encode(image: Image.Image, file_format: str = "PNG", orientation: int | None = None) -> bytes:
    exif = Image.Exif()
    if orientation is not None:
        exif[0x0112] = orientation
    buffer = BytesIO()
    image.save(buffer, format=file_format, exif=exif)
    return buffer.getvalue()


def red_left_blue_right() -> Image.Image:
    image = Image.new("RGB", (4, 2), RED)
    image.paste(BLUE, (2, 0, 4, 2))
    return image


def test_keeps_left_and_right() -> None:
    data = encode(red_left_blue_right())

    loaded = load_image(data)

    assert loaded.pixels.shape == (2, 4, 3)
    assert loaded.pixels.dtype == np.uint8
    assert tuple(loaded.pixels[0, 0]) == RED
    assert tuple(loaded.pixels[0, 3]) == BLUE
    assert loaded.sha256 == hashlib.sha256(data).hexdigest()


def test_pixels_cannot_be_changed() -> None:
    loaded = load_image(encode(red_left_blue_right()))

    with pytest.raises(ValueError, match="read-only"):
        loaded.pixels[0, 0] = 0


def test_sideways_phone_photo_is_opened_upright() -> None:
    # Orientation 6: the stored left side is the top of the real picture.
    loaded = load_image(encode(red_left_blue_right(), "JPEG", orientation=6))

    assert loaded.pixels.shape == (4, 2, 3)
    assert loaded.pixels[0, 0, 0] > 200
    assert loaded.pixels[3, 0, 2] > 200


def test_transparent_image_needs_a_background() -> None:
    data = encode(Image.new("RGBA", (2, 2), (255, 0, 0, 0)))

    with pytest.raises(ImageInputError, match="background"):
        load_image(data)
    assert tuple(load_image(data, background_hex="#FFFFFF").pixels[0, 0]) == (255, 255, 255)


def test_opaque_alpha_channel_is_accepted() -> None:
    data = encode(Image.new("RGBA", (2, 2), (255, 0, 0, 255)))

    assert tuple(load_image(data).pixels[0, 0]) == RED


def test_rejects_invalid_background() -> None:
    with pytest.raises(ImageInputError, match="background"):
        load_image(encode(red_left_blue_right()), background_hex="white")


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"this is not an image",
        encode(red_left_blue_right(), "GIF"),
        encode(Image.effect_noise((64, 64), 50))[:-400],
        encode(Image.new("I;16", (2, 2))),
    ],
    ids=["empty", "text", "gif", "truncated", "16-bit"],
)
def test_rejects_unusable_files(data: bytes) -> None:
    with pytest.raises(ImageInputError):
        load_image(data)


def test_rejects_too_large_file() -> None:
    with pytest.raises(ImageInputError, match="20 MB"):
        load_image(b"\0" * (MAX_FILE_BYTES + 1))


@pytest.mark.parametrize("size", [(8000, 5001), (20000, 20000)])
def test_rejects_too_many_pixels(size: tuple[int, int]) -> None:
    with pytest.raises(ImageInputError, match="pixels"):
        load_image(encode(Image.new("1", size)))
