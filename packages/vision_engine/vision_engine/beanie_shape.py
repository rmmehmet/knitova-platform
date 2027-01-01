"""Find the outline, turn-up edge and colour of one flat beanie in a photo."""

from dataclasses import dataclass
from threading import Lock
from typing import Literal

import cv2
import numpy as np
from numpy.typing import NDArray

Pixels = NDArray[np.uint8]
Mask = NDArray[np.bool_]

# Where the crown of the beanie points in the photo.
Crown = Literal["up", "right", "down", "left"]
# Quarter turns against the clock that bring the crown to the top.
_TURNS: dict[Crown, int] = {"up": 0, "right": 1, "down": 2, "left": 3}

# First choices, adjusted with a few real photos. They are not proven limits.
_WORKING_PIXELS = 700
_MIN_SIDE_PIXELS = 80
_MIN_AREA_SHARE = 0.08
_SECOND_PART_SHARE = 0.25
_MIN_CONTRAST = 7.0
_MIN_LINE_DEPTH = 2.5
_STRIPS = 9
_CLEAR_STRIPS = 7

# OpenCV has one random generator for the whole program.
_same_result = Lock()


class PhotoAnalysisError(Exception):
    """No single beanie can be told apart from the background."""


@dataclass(frozen=True)
class Region:
    """A rectangle in the upright photo, in pixels. The end is not included."""

    left: int
    top: int
    right: int
    bottom: int


@dataclass(frozen=True)
class BeanieShape:
    """Positions belong to `pixels`, the marked part turned so that the crown is at the top."""

    pixels: Pixels
    mask: Mask
    left: int
    top: int
    right: int
    bottom: int
    fold_y: int | None
    color_hex: str
    is_cut_off: bool
    outline: tuple[tuple[int, int], ...]
    """Points in the photo, not in `pixels`."""
    fold_line: tuple[tuple[int, int], tuple[int, int]] | None
    """The turn-up edge in the photo."""

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top


def crop(pixels: Pixels, region: Region | None) -> tuple[Pixels, Region]:
    """The marked part of the photo, or all of it."""
    height, width = pixels.shape[:2]
    area = region or Region(0, 0, width, height)
    if not (0 <= area.left < area.right <= width and 0 <= area.top < area.bottom <= height):
        raise ValueError("The region must lie inside the photo.")
    return pixels[area.top : area.bottom, area.left : area.right], area


def find_beanie(pixels: Pixels, region: Region | None = None, crown: Crown = "up") -> BeanieShape:
    """Find the one beanie in the marked part, whose rim must show some background.

    Raises:
        PhotoAnalysisError: If no beanie, or more than one, stands out.
    """
    part, area = crop(pixels, region)
    if min(part.shape[:2]) < _MIN_SIDE_PIXELS:
        raise PhotoAnalysisError("The marked part is too small.")
    turned = upright(part, crown)

    scale = min(1.0, _WORKING_PIXELS / max(turned.shape[:2]))
    small = _resized(turned, scale)
    small_mask = _separate(small, several_is_error=region is None)
    mask = (
        cv2.resize(small_mask.astype(np.uint8), turned.shape[1::-1], interpolation=cv2.INTER_LINEAR)
        > 0
    )
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    top, bottom = int(rows[0]), int(rows[-1]) + 1
    left, right = int(columns[0]), int(columns[-1]) + 1

    fold_small = _fold(small, small_mask)
    fold_y = None if fold_small is None else min(round(fold_small / scale), bottom - 1)
    color = np.median(turned[_shrunk(mask, 0.05)], axis=0).round().astype(int)

    def in_photo(x: int, y: int) -> tuple[int, int]:
        height, width = part.shape[:2]
        x, y = _turned_back(x, y, width, height, _TURNS[crown])
        return x + area.left, y + area.top

    contours, _ = cv2.findContours(small_mask.astype(np.uint8), cv2.RETR_EXTERNAL, 2)
    points = cv2.approxPolyDP(max(contours, key=cv2.contourArea), 1.5, True).reshape(-1, 2)
    return BeanieShape(
        pixels=turned,
        mask=mask,
        left=left,
        top=top,
        right=right,
        bottom=bottom,
        fold_y=fold_y,
        color_hex="#{:02X}{:02X}{:02X}".format(*color),
        is_cut_off=_is_cut_off(mask, area, pixels.shape[:2], crown),
        outline=tuple(in_photo(round(x / scale), round(y / scale)) for x, y in points.tolist()),
        fold_line=(
            None if fold_y is None else (in_photo(left, fold_y), in_photo(right - 1, fold_y))
        ),
    )


def upright(part: Pixels, crown: Crown) -> Pixels:
    """Turn a part of the photo so that the crown is at the top."""
    return np.ascontiguousarray(np.rot90(part, _TURNS[crown]))


def _turned_back(x: int, y: int, width: int, height: int, turns: int) -> tuple[int, int]:
    """Where a point of the turned picture was. `width` and `height` are those before the turn."""
    if turns == 1:
        return width - 1 - y, x
    if turns == 2:
        return width - 1 - x, height - 1 - y
    if turns == 3:
        return y, height - 1 - x
    return x, y


def _resized(pixels: Pixels, scale: float) -> Pixels:
    if scale == 1.0:
        return pixels
    size = (round(pixels.shape[1] * scale), round(pixels.shape[0] * scale))
    return np.asarray(cv2.resize(pixels, size, interpolation=cv2.INTER_AREA), dtype=np.uint8)


def _separate(pixels: Pixels, *, several_is_error: bool) -> Mask:
    """Separate the beanie from everything that looks like the rim of the picture."""
    height, width = pixels.shape[:2]
    lab = cv2.cvtColor(pixels.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
    rim = max(2, round(min(height, width) * 0.02))
    marks = np.full((height, width), cv2.GC_PR_FGD, dtype=np.uint8)
    marks[:rim] = marks[-rim:] = cv2.GC_BGD
    marks[:, :rim] = marks[:, -rim:] = cv2.GC_BGD
    # Parts that look like the rim are probably background too.
    around = np.median(lab[marks == cv2.GC_BGD], axis=0)
    marks[(marks == cv2.GC_PR_FGD) & (np.linalg.norm(lab - around, axis=2) < 6)] = cv2.GC_PR_BGD
    if np.count_nonzero(marks == cv2.GC_PR_FGD) < _MIN_AREA_SHARE * marks.size / 2:
        raise PhotoAnalysisError("Nothing stands out from the background.")
    with _same_result:
        cv2.setRNGSeed(1)
        cv2.grabCut(
            cv2.cvtColor(pixels, cv2.COLOR_RGB2BGR),
            marks,
            (0, 0, 1, 1),  # Not used in this mode.
            np.zeros((1, 65)),
            np.zeros((1, 65)),
            5,
            cv2.GC_INIT_WITH_MASK,
        )
    found = np.isin(marks, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    size = max(3, round(min(height, width) * 0.02)) | 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    opened = cv2.morphologyEx(found, cv2.MORPH_OPEN, kernel)
    closed = np.asarray(cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel), dtype=np.uint8)

    count, labels, stats, _ = cv2.connectedComponentsWithStats(closed)
    areas = stats[1:, cv2.CC_STAT_AREA]
    if count < 2 or areas.max() < _MIN_AREA_SHARE * marks.size:
        raise PhotoAnalysisError("Nothing stands out from the background.")
    if several_is_error and np.count_nonzero(areas > _SECOND_PART_SHARE * areas.max()) > 1:
        raise PhotoAnalysisError("There is more than one object.")
    largest = (labels == 1 + int(areas.argmax())).astype(np.uint8)
    contours, _ = cv2.findContours(largest, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled = np.zeros_like(largest)
    cv2.drawContours(filled, contours, -1, 1, cv2.FILLED)
    mask = np.asarray(filled > 0)
    if mask.mean() > 0.97 or np.all(mask):
        raise PhotoAnalysisError("No background is visible.")
    difference = np.median(lab[mask], axis=0) - np.median(lab[~mask], axis=0)
    if np.linalg.norm(difference) < _MIN_CONTRAST:
        raise PhotoAnalysisError("The beanie is too similar to the background.")
    return mask


def _shrunk(mask: Mask, share: float) -> Mask:
    """The mask without its edge, where shadows and background mix in."""
    step = max(1, max(mask.shape) // 400)
    small = mask[::step, ::step].astype(np.uint8)
    rows, columns = np.nonzero(small)
    size = 2 * max(1, round(min(np.ptp(rows), np.ptp(columns)) * share)) + 1
    inner = cv2.erode(small, np.ones((size, size), np.uint8), borderValue=0)
    large = np.kron(inner, np.ones((step, step), np.uint8))[: mask.shape[0], : mask.shape[1]]
    return np.asarray(large > 0) & mask if large.any() else mask


def _fold(pixels: Pixels, mask: Mask) -> int | None:
    """The shadow line above the turn-up. A less clear line counts if the beanie gets wider there."""
    lightness = cv2.cvtColor(pixels, cv2.COLOR_RGB2LAB)[:, :, 0].astype(np.float64) * 100 / 255
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    top, height = int(rows[0]), int(np.ptp(rows)) + 1
    left, width = int(columns[0]), int(np.ptp(columns)) + 1
    first, last = top + round(height * 0.3), top + round(height * 0.9)
    near = max(3, round(height * 0.035))
    found: list[int] = []
    for strip in range(_STRIPS):
        start = left + round(width * (0.1 + 0.8 * strip / _STRIPS))
        end = left + round(width * (0.1 + 0.8 * (strip + 1) / _STRIPS))
        profile = cv2.GaussianBlur(lightness[:, start:end].mean(axis=1), (1, 0), 1).ravel()
        depths = [
            min(
                profile[y - near : y - near // 2].mean(),
                profile[y + near // 2 + 1 : y + near + 1].mean(),
            )
            - profile[y]
            for y in range(first, last)
        ]
        best = int(np.argmax(depths))
        if depths[best] >= _MIN_LINE_DEPTH:
            found.append(first + best)
    if len(found) <= _STRIPS // 2:
        return None
    middle = round(float(np.median(found)))
    # The line may be slightly tilted or curved, but the strips must agree about it.
    agreeing = sum(abs(y - middle) <= height * 0.04 for y in found)
    if agreeing <= _STRIPS // 2:
        return None
    if agreeing >= _CLEAR_STRIPS:
        return middle  # The outline may hide the wider part, for example beside another beanie.
    widths = mask.sum(axis=1)
    above = np.median(widths[max(top, middle - 3 * near) : middle - near])
    below = np.median(widths[middle + near : middle + 3 * near])
    return middle if below > above * 1.005 else None


def _is_cut_off(mask: Mask, area: Region, photo: tuple[int, int], crown: Crown) -> bool:
    """Whether the beanie reaches the edge of the photo itself."""
    part = np.rot90(mask, -_TURNS[crown])
    near = 1 + round(max(part.shape) * 0.03)
    height, width = photo
    return bool(
        (area.left == 0 and part[:, :near].any())
        or (area.top == 0 and part[:near].any())
        or (area.right == width and part[:, -near:].any())
        or (area.bottom == height and part[-near:].any())
    )
