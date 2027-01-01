"""Estimate sizes and knitting density from a photo of a beanie whose width is known."""

from dataclasses import dataclass
from enum import StrEnum

import cv2
import numpy as np
from numpy.typing import NDArray

from vision_engine.beanie_shape import BeanieShape, Crown, Pixels, Region, find_beanie

# First choices, adjusted with a few real photos. They are not proven limits.
_PATCHES = 5
_MIN_PER_10CM, _MAX_PER_10CM = 20, 120
_MIN_REPEAT_PIXELS = 3
_MIN_RELIEF = 1.0  # Light and shadow of the stitches, in steps of 255.
_MIN_PEAK = 40.0  # How far the repeat stands out from the rest, in power.
_HALF_SHARE = 0.15
_AGREEMENT = 0.08


class PhotoNote(StrEnum):
    """Why a value is missing."""

    CUT_OFF = "cut_off"
    NO_TURN_UP = "no_turn_up"
    COLUMNS_UNCLEAR = "columns_unclear"
    ROWS_UNCLEAR = "rows_unclear"


@dataclass(frozen=True)
class BeaniePhotoFindings:
    """Estimates. Columns are those that can be seen: a rib hides some stitches."""

    shape: BeanieShape
    height_mm: float | None
    turn_up_mm: float | None
    columns_per_10cm: float | None
    rows_per_10cm: float | None
    notes: tuple[PhotoNote, ...]


def analyse_beanie_photo(
    pixels: Pixels, width_mm: float, region: Region | None = None, crown: Crown = "up"
) -> BeaniePhotoFindings:
    """Read a photo taken from directly above. `width_mm` is the real width of the flat beanie.

    Raises:
        PhotoAnalysisError: If no single beanie can be found.
    """
    if not width_mm > 0:
        raise ValueError("The width must be greater than 0.")
    shape = find_beanie(pixels, region, crown)
    if shape.is_cut_off:  # The known width does not belong to the visible part.
        return BeaniePhotoFindings(shape, None, None, None, None, (PhotoNote.CUT_OFF,))
    pixels_per_mm = shape.width / width_mm
    columns, rows = _density(shape, pixels_per_mm)
    turn_up = None if shape.fold_y is None else (shape.bottom - shape.fold_y) / pixels_per_mm
    missing = (
        (PhotoNote.NO_TURN_UP, turn_up),
        (PhotoNote.COLUMNS_UNCLEAR, columns),
        (PhotoNote.ROWS_UNCLEAR, rows),
    )
    return BeaniePhotoFindings(
        shape=shape,
        height_mm=shape.height / pixels_per_mm,
        turn_up_mm=turn_up,
        columns_per_10cm=columns,
        rows_per_10cm=rows,
        notes=tuple(note for note, value in missing if value is None),
    )


def _density(shape: BeanieShape, pixels_per_mm: float) -> tuple[float | None, float | None]:
    """Columns and rows in 10 cm, measured on the flattest part: the turn-up or the lower body."""
    start = shape.bottom - round(shape.height * 0.4) if shape.fold_y is None else shape.fold_y
    depth = shape.bottom - start
    side = round(shape.width * 0.1)
    part = shape.pixels[
        start + round(depth * 0.15) : shape.bottom - round(depth * 0.12),
        shape.left + side : shape.right - side,
    ]
    size = min(part.shape[:2])
    if size < 20 * _MIN_REPEAT_PIXELS:
        return None, None
    light = cv2.cvtColor(part, cv2.COLOR_RGB2LAB)[:, :, 0].astype(np.float64)
    light -= cv2.GaussianBlur(light, (0, 0), max(1.0, pixels_per_mm * 2.5))  # Folds and shadows.
    if light.std() < _MIN_RELIEF:
        return None, None
    starts = np.linspace(0, part.shape[1] - size, _PATCHES).round().astype(int)
    powers = [_power(light[:size, x : x + size]) for x in starts]
    return (
        _agreed([_repeat(power, pixels_per_mm) for power in powers]),
        _agreed([_repeat(power.T, pixels_per_mm) for power in powers]),
    )


def _power(patch: NDArray[np.float64]) -> NDArray[np.float64]:
    window = np.hanning(patch.shape[0])
    size = max(1024, 2 * cv2.getOptimalDFTSize(patch.shape[0]))
    spectrum = np.fft.fftshift(np.fft.fft2(patch * np.outer(window, window), (size, size)))
    return np.asarray(np.abs(spectrum) ** 2, dtype=np.float64)


def _repeat(power: NDArray[np.float64], pixels_per_mm: float) -> float | None:
    """The strongest repeat from left to right in 10 cm. The fabric may be tilted a little."""
    size = power.shape[0]
    per_10cm = (np.arange(size) - size // 2) / size * pixels_per_mm * 100
    across, along = per_10cm[None, :], per_10cm[:, None]
    distance = np.hypot(across, along)
    wedge = (across > 0) & (np.abs(along) <= 0.2 * across)
    highest = min(float(_MAX_PER_10CM), pixels_per_mm * 100 / _MIN_REPEAT_PIXELS)
    steps = np.arange(_MIN_PER_10CM, highest, 0.5)
    if len(steps) < 20:
        return None
    places = np.searchsorted(steps, distance[wedge] + 0.25) - 1
    strength = np.zeros(len(steps))
    inside = (places >= 0) & (distance[wedge] < highest)
    np.maximum.at(strength, places[inside], power[wedge][inside])
    best = int(strength.argmax())
    if strength[best] < _MIN_PEAK * np.median(strength):
        return None
    # A stitch has two legs, so twice the number of columns can look stronger than the columns.
    near = np.abs(steps - steps[best] / 2) <= steps[best] * 0.04
    if near.any() and strength[near].max() >= _HALF_SHARE * strength[best]:
        half = int(np.flatnonzero(near)[strength[near].argmax()])
        if 0 < half < len(steps) - 1 and strength[half] == strength[half - 2 : half + 3].max():
            best = half
    return float(steps[best]) if 0 < best < len(steps) - 1 else None


def _agreed(values: list[float | None]) -> float | None:
    """The middle value, when most patches agree about it."""
    known = [value for value in values if value is not None]
    if len(known) <= _PATCHES // 2:
        return None
    middle = float(np.median(known))
    close = [value for value in known if abs(value - middle) <= _AGREEMENT * middle]
    return float(np.mean(close)) if len(close) > _PATCHES // 2 else None
