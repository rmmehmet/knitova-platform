"""Draws test beanies with known sizes. They are not photos."""

import cv2
import numpy as np
from numpy.typing import NDArray

Pixels = NDArray[np.uint8]


def fabric(
    size: tuple[int, int],
    column_px: float,
    row_px: float,
    color: tuple[int, int, int] = (40, 70, 130),
) -> Pixels:
    """Knitted columns and rows as soft waves. Each column has two legs, as a stitch has."""
    height, width = size
    x, y = np.arange(width) / column_px * 2 * np.pi, np.arange(height) / row_px * 2 * np.pi
    light = 10 * np.cos(x) + 8 * np.cos(2 * x) + 9 * np.cos(y)[:, None]
    light = light + np.random.default_rng(1).normal(0, 3, size)
    pixels = np.clip(np.array(color) + light[:, :, None], 0, 255)
    return np.asarray(pixels, dtype=np.uint8)


def beanie_photo(
    *,
    background: tuple[int, int, int] = (225, 222, 215),
    color: tuple[int, int, int] = (40, 70, 130),
    turn_up: bool = True,
    column_px: float = 12,
    row_px: float = 8,
    at: tuple[int, int] = (150, 100),
    photo_size: tuple[int, int] = (900, 900),
) -> Pixels:
    """A beanie 600 pixels wide and 650 high, with a turn-up of 220, at `at` (left, top)."""
    photo = np.full((*photo_size, 3), background, np.uint8)
    add_beanie(photo, color, turn_up, column_px, row_px, at)
    return photo


def add_beanie(
    photo: Pixels,
    color: tuple[int, int, int],
    turn_up: bool = True,
    column_px: float = 12,
    row_px: float = 8,
    at: tuple[int, int] = (150, 100),
) -> None:
    left, top = at
    shape = np.zeros(photo.shape[:2], np.uint8)
    inset = 12 if turn_up else 0
    cv2.ellipse(shape, (left + 300, top + 250), (299 - inset, 250), 0, 180, 360, 1, cv2.FILLED)
    cv2.rectangle(shape, (left + inset, top + 250), (left + 599 - inset, top + 649), 1, cv2.FILLED)
    if turn_up:
        cv2.rectangle(shape, (left, top + 430), (left + 599, top + 649), 1, cv2.FILLED)
    knitted = fabric(photo.shape[:2], column_px, row_px, color)
    if turn_up:
        knitted[top + 427 : top + 433] = (knitted[top + 427 : top + 433] * 0.45).astype(np.uint8)
    photo[shape > 0] = knitted[shape > 0]
