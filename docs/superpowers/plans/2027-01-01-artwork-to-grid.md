# Artwork to Stitch Grid Implementation Plan

> **For agentic workers:** use superpowers:executing-plans. Write tests first. Never commit; give the product owner the commands and one message per task.

**Goal:** Turn a flat motif image into stitch-grid cells and place them in a beanie section.

**Architecture:** `vision_engine` opens and checks the file. `knit_engine` turns plain pixels into cells and places the motif. Neither package imports the other.

**Tech Stack:** Python 3.12, NumPy, OpenCV, Pillow, Pydantic, pytest, mypy, Ruff.

**Spec:** [Phase 1 design](../specs/2026-12-26-phase-1-knit-core-design.md) and [Knit Engine](../../KNIT_ENGINE.md)

## Global Constraints
- Same image and settings give the same result on the same computer.
- The top of the image is the last row knitted. Left stays left.
- No dithering and no blending: every stitch gets exactly one palette colour.
- Nothing is cropped, filled or stretched silently.

## Decisions in this plan
- **Reduce colours first, then let the pixels under each stitch vote.** Shrinking the image first would blend neighbouring colours into shades that are not in the design. The cost: lines thinner than about half a stitch can disappear.
- **The motif keeps its real proportions.** The user gives its width in stitches; the height follows from the gauge.
- **Transparent images need a stated background colour.** Otherwise they are rejected.
- **Pillow becomes a direct dependency.** It is already installed through ReportLab, and can read the image size before decoding the file.

## Review Focus
| Input | Expected | Pinned in |
|---|---|---|
| Phone photo stored sideways (EXIF rotation) | Opened upright | Task 1 |
| Very large image, or a text file named `.png` | Clear error, no crash | Task 1 |
| Image with fewer colours than allowed | Only the real colours are returned | Task 2 |
| More stitches than image pixels | Works, without empty cells | Task 2 |
| Repeat that does not fit the section | Leftover stitches and rows are reported | Task 3 |

---

### Task 1: Open an image safely

**Files:**
- Create: `packages/vision_engine/vision_engine/__init__.py`, `py.typed`, `image_input.py`; `packages/vision_engine/tests/test_image_input.py`
- Modify: `pyproject.toml` (Pillow; add `packages/vision_engine` to the tool paths), `uv.lock`, `packages/vision_engine/README.md`

**Produces:**
- `ImageInputError(Exception)`
- `LoadedImage`: frozen dataclass with `pixels: NDArray[np.uint8]` (height × width × 3, RGB, read-only) and `sha256: str` of the original bytes
- `load_image(data: bytes, background_hex: str | None = None) -> LoadedImage`

**Rules:** PNG or JPEG by content, not by name; at most 20 MB and 40 million pixels, checked before decoding. These limits are protective choices, not technical facts.

- [ ] **Tests:** red-left, blue-right PNG keeps its sides; EXIF orientation 6 is applied; transparent PNG without a background is rejected, and with `#FFFFFF` is white there; fully opaque PNG with an alpha channel is accepted; GIF, text, empty, truncated, oversized file and oversized dimensions raise `ImageInputError`; the hash matches the input bytes.
- [ ] **Implement, run all checks.** Commit: `feat(vision): add safe image loading`

### Task 2: Pixels to cells

**Files:**
- Create: `packages/knit_engine/knit_engine/artwork.py`, `packages/knit_engine/tests/test_artwork.py`

**Produces:**
- `ArtworkGrid(cells: tuple[tuple[int, ...], ...], colors_hex: tuple[str, ...])`: frozen, row 0 knitted first
- `rows_for_artwork(pixel_width: int, pixel_height: int, stitches: int, gauge: Gauge) -> int` = stitches × height ÷ width × stitch aspect ratio, halves up; below 1 raises `DimensionError`
- `artwork_to_grid(pixels: NDArray[np.uint8], stitches: int, rows: int, max_colors: int) -> ArtworkGrid`

**Method:** convert to CIELAB; k-means from a fixed starting choice (most common colour first, then repeatedly the colour farthest from those chosen); each stitch takes the most common colour among its pixels, ties going to the lower index. Colours are ordered by number of stitches, most first, then by hex value. Colours that win no stitch are left out. When there are more stitches than pixels, each stitch takes its nearest pixel.

- [ ] **Tests:** a square image at 20 × 28 gauge and 20 stitches needs 28 rows; an L-shaped motif comes out with its foot at row 0 and on its original side; a two-colour image with `max_colors=4` returns two colours with their exact hex values; softened edges between two colours with `max_colors=2` add no third colour; slight noise on a two-colour image gives the same cells as the clean image; 4 × 4 pixels to 10 × 10 stitches works; two runs are equal; `max_colors`, `stitches` or `rows` of 0 raise `ValueError`.
- [ ] **Implement, run all checks.** Commit: `feat(knit): convert artwork to stitch grid`

### Task 3: Place the motif

**Files:**
- Create: `packages/knit_engine/knit_engine/placement.py`, `packages/knit_engine/tests/test_placement.py`
- Modify: `docs/KNIT_ENGINE.md`, `CLAUDE.md`, `packages/knit_engine/README.md`

**Produces:**
- `Placement(StrEnum)`: `CENTERED="centered"`, `REPEATED="repeated"`
- `PlacedMotif(cells, leftover_stitches: int, leftover_rows: int)`: frozen; leftovers are 0 when centred
- `place_motif(motif: tuple[tuple[int, ...], ...], stitches: int, rows: int, placement: Placement, background: int = 0) -> PlacedMotif`

**Rules:** repeats start at row 0, stitch 0; an incomplete repeat is cut at the far edge and its size reported. Centred motifs larger than the section raise `DimensionError`. When the space is uneven, the extra stitch goes right and the extra row goes above.

- [ ] **Tests:** 2 × 1 motif repeated over 6 × 2 has no leftovers; over 5 × 2 has 1 leftover stitch; 1 × 1 centred in 4 × 3 sits at row 1, stitch 1; oversized centred motif is rejected; an asymmetrical motif is never mirrored; the result builds a valid `BeaniePattern` and passes through `validate_pattern`.
- [ ] **Implement, run all checks.** Commit: `feat(knit): place motif in section`

## Not included
Finding a motif in a photo, matching colours to real yarns, automatic noise removal, and saving images.
