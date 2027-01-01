"""Convert flat artwork to a stitch grid."""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

import cv2
import numpy as np
from numpy.typing import NDArray

from knit_engine.errors import DimensionError
from knit_engine.gauge import Gauge
from knit_engine.sizing import round_half_up

_SAMPLES_PER_SIDE = 8  # Each stitch is decided by 8 x 8 evenly spaced samples.
_MAX_ITERATIONS = 50
_SIMILAR = 10.0  # Lab distance. The same artwork colour moves less when the grid changes.


@dataclass(frozen=True)
class ArtworkGrid:
    """Cells with row 0 knitted first. Each cell is a position in colors_hex."""

    cells: tuple[tuple[int, ...], ...]
    colors_hex: tuple[str, ...]


def rows_for_artwork(pixel_width: int, pixel_height: int, stitches: int, gauge: Gauge) -> int:
    """Return the rows that keep the artwork's proportions at this width.

    Raises:
        DimensionError: If the artwork is too flat for a single row.
    """
    _require_positive(pixel_width=pixel_width, pixel_height=pixel_height, stitches=stitches)
    exact = Decimal(stitches * pixel_height) / pixel_width * gauge.stitch_aspect_ratio
    rows = round_half_up(exact)
    if rows == 0:
        raise DimensionError(f"The artwork is too flat for one row at {stitches} stitches wide.")
    return rows


def artwork_to_grid(
    pixels: NDArray[np.uint8], stitches: int, rows: int, max_colors: int
) -> ArtworkGrid:
    """Give every stitch the most common colour of the artwork beneath it.

    Colours are reduced before the image is divided into stitches, so no
    blended colours appear. Colours are ordered by how many stitches use them.
    """
    _require_positive(stitches=stitches, rows=rows, max_colors=max_colors)
    if pixels.ndim != 3 or pixels.shape[2] != 3 or pixels.dtype != np.uint8 or not pixels.size:
        raise ValueError("Pixels must be a non-empty 8-bit RGB image.")

    samples = pixels[
        np.ix_(_positions(pixels.shape[0], rows), _positions(pixels.shape[1], stitches))
    ]
    flat = samples.reshape(-1, 3)
    labels = _cluster(flat, max_colors)
    colors = [_typical_color(flat[labels == label]) for label in range(int(labels.max()) + 1)]

    blocks = labels.reshape(rows, _SAMPLES_PER_SIDE, stitches, _SAMPLES_PER_SIDE)
    votes = np.stack([(blocks == label).sum(axis=(1, 3)) for label in range(len(colors))])
    winners = votes.argmax(axis=0)

    used, counts = np.unique(winners, return_counts=True)
    order = sorted(
        zip(used.tolist(), counts.tolist(), strict=True), key=lambda u: (-u[1], colors[u[0]])
    )
    new_index = {label: index for index, (label, _) in enumerate(order)}
    return ArtworkGrid(
        # The image starts at the top, knitting starts at the bottom.
        cells=tuple(tuple(new_index[label] for label in row) for row in winners[::-1].tolist()),
        colors_hex=tuple(colors[label] for label, _ in order),
    )


def match_colors(wanted: Sequence[str], available: Sequence[str]) -> tuple[int | None, ...]:
    """Find each wanted colour among the available ones, or None if none is similar.

    The colours of an artwork can change slightly, and change places, with its size.
    """
    if not wanted:
        return ()
    points, centers = _lab_of(wanted), _lab_of(available)
    nearest = _nearest(points, centers)
    distances = np.sqrt(((points - centers[nearest]) ** 2).sum(axis=1))
    return tuple(
        index if distance <= _SIMILAR else None
        for index, distance in zip(nearest.tolist(), distances.tolist(), strict=True)
    )


def _require_positive(**values: int) -> None:
    for name, value in values.items():
        if value < 1:
            raise ValueError(f"{name} must be at least 1.")


def _positions(length: int, cells: int) -> NDArray[np.int64]:
    """Return the pixel under each evenly spaced sample along one side."""
    count = cells * _SAMPLES_PER_SIDE
    return (2 * np.arange(count, dtype=np.int64) + 1) * length // (2 * count)


def _typical_color(rgb: NDArray[np.uint8]) -> str:
    red, green, blue = np.quantile(rgb, 0.5, axis=0, method="lower").astype(int).tolist()
    return f"#{red:02X}{green:02X}{blue:02X}"


def _cluster(rgb: NDArray[np.uint8], max_colors: int) -> NDArray[np.int64]:
    """Group similar colours with k-means. Group 0 has the most samples."""
    packed = rgb.astype(np.int64) @ np.array([65536, 256, 1], dtype=np.int64)
    values, inverse, counts = np.unique(packed, return_inverse=True, return_counts=True)
    if len(values) <= max_colors:
        groups = np.arange(len(values), dtype=np.int64)
    else:
        unique_rgb = np.stack([values >> 16, (values >> 8) & 255, values & 255], axis=1)
        lab = _to_lab(unique_rgb)
        groups = _k_means(lab, counts, _starting_centers(unique_rgb, lab, counts, max_colors))

    sizes = np.bincount(groups, weights=counts)
    by_size = np.argsort(-sizes, kind="stable")
    rank = np.empty_like(by_size)
    rank[by_size] = np.arange(len(by_size))
    _, compact = np.unique(rank[groups], return_inverse=True)
    return np.asarray(compact[inverse], dtype=np.int64)


def _lab_of(colors_hex: Sequence[str]) -> NDArray[np.float64]:
    return _to_lab(np.array([list(bytes.fromhex(color[1:])) for color in colors_hex]))


def _to_lab(rgb: NDArray[np.int64]) -> NDArray[np.float64]:
    scaled = (rgb.astype(np.float32) / 255).reshape(-1, 1, 3)
    return cv2.cvtColor(scaled, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float64)


def _starting_centers(
    rgb: NDArray[np.int64],
    lab: NDArray[np.float64],
    counts: NDArray[np.int64],
    max_colors: int,
) -> NDArray[np.float64]:
    """Choose the most common colour, then common colours far from those chosen.

    Similar colours are counted together so that noise does not hide them.
    """
    _, bins = np.unique((rgb >> 4) @ np.array([256, 16, 1]), return_inverse=True)
    weight = np.bincount(bins, weights=counts)
    means = np.stack([np.bincount(bins, weights=counts * lab[:, i]) for i in range(3)], axis=1)
    means /= weight[:, None]

    chosen = [int(weight.argmax())]
    distance = ((means - means[chosen[0]]) ** 2).sum(axis=1)
    while len(chosen) < min(max_colors, len(means)):
        chosen.append(int((distance * weight).argmax()))
        distance = np.minimum(distance, ((means - means[chosen[-1]]) ** 2).sum(axis=1))
    return means[chosen]


def _k_means(
    points: NDArray[np.float64], counts: NDArray[np.int64], centers: NDArray[np.float64]
) -> NDArray[np.int64]:
    groups = _nearest(points, centers)
    for _ in range(_MAX_ITERATIONS):
        for index in range(len(centers)):
            members = groups == index
            if members.any():
                centers[index] = np.average(points[members], axis=0, weights=counts[members])
        updated = _nearest(points, centers)
        if np.array_equal(updated, groups):
            break
        groups = updated
    return groups


def _nearest(points: NDArray[np.float64], centers: NDArray[np.float64]) -> NDArray[np.int64]:
    distances = np.stack([((points - center) ** 2).sum(axis=1) for center in centers])
    return distances.argmin(axis=0).astype(np.int64)
