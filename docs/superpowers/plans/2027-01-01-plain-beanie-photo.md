# Plain Beanie Photo Analysis Implementation Plan

> **For agentic workers:** use superpowers:executing-plans. Write tests first. Never commit; give the product owner the commands and one message per task.

**Goal:** From one photo of one plain beanie and its real width, propose the outline, turn-up, colour and visible knitting density.

**Architecture:** New modules in `packages/vision_engine`. They return proposals only and import nothing from the Knit Engine. The command-line tool later turns confirmed proposals into a pattern.

**Tech Stack:** Python 3.12, NumPy, OpenCV, Pillow, pytest, mypy, Ruff. No new dependencies and no downloaded model.

**Spec:** [Phase 1 design](../specs/2026-12-26-phase-1-knit-core-design.md)

**Status:** done on 2027-01-02, with these changes:
- The user marks the beanie and says where the crown points, because most photos show several beanies.
- Density is part of `beanie_photo.py`; patches must agree within 8 %, not 5 %, because knitted fabric is stretched unevenly.
- The web interface draws the outline over the photo, instead of a separate picture or the command-line tool.
- A motif can be cut out of a photo as well (D-024).

**Trial with the private photos**, assuming a width of 195 mm: the outline was found for 10 of 11 marked beanies; dark brown on dark wood was refused. Columns were 37 to 48 per 10 cm and rows 59 to 71, where they were reported. Several of these beanies touch the edge of their photo; the program refuses to measure those, and they were measured for this trial only. Nobody has counted the stitches, so this shows agreement, not accuracy. When the marking was moved by up to 25 pixels, sizes changed by a few per cent and the turn-up was found in 35 of 36 tries.

## What the trial showed
One private photo, 377 × 507 pixels, was tried outside the project. The beanie's width was assumed to be 195 mm.

| Finding | Result | Judgement |
|---|---|---|
| Outline | Followed the visible edge | Good on a plain background; text covering the crown was cut out of the shape |
| Turn-up edge | Found at the dark line, where the width also steps | Good |
| Columns | 42–43 per 10 cm on the turn-up, a strong signal | Usable as an estimate |
| Rows | 59–61 per 10 cm, a weak signal | Uncertain at this resolution |

The photo touches the left border, so its width and every value based on it are approximate. This is one photo, not proof of accuracy.

## Global Constraints
- Every value is a proposal with source `estimated`. Nothing enters a pattern without the user's confirmation.
- A value that cannot be measured is `None` with a reason. It is never filled in.
- Visible columns are not called stitches: in ribbed or double-faced fabric some stitches are hidden (O-011).
- The user gives the real width. It is never guessed from the photo.
- The same photo and width give the same result on the same computer.
- Private photos are never used in committed tests. Committed tests draw their own images.

## Decisions in this plan
- **OpenCV instead of a segmentation model for now.** It needs a plain background that differs from the beanie. A model is reconsidered, with its licence and size, if real photos fail.
- **The photo is taken from directly above.** Perspective is not corrected.
- **The user checks an overlay image.** The software cannot recognise a covered crown or tightly overlapping beanies, so the found outline is always shown.

## Review Focus
| Input | Expected | Pinned in |
|---|---|---|
| Beanie cut off by the photo's edge | Outline shown; sizes and density are `None`, with a reason | Tasks 1, 2 |
| Beanie nearly the same colour as the background | Clear error, no random shape | Task 1 |
| Several separate beanies | Clear error | Task 1 |
| Low resolution or blur | Density is `None`, with a reason | Task 2 |
| No turn-up | Reported as not found | Task 1 |

---

### Task 1: Outline, turn-up and colour

**Files:** create `vision_engine/beanie_shape.py`, `tests/photo_samples.py` (draws test beanies), `tests/test_beanie_shape.py`

**Produces:**
- `PhotoAnalysisError(Exception)`
- `BeanieShape`, frozen: `mask`, `left`, `top`, `right`, `bottom` (pixels, end exclusive), `fold_y: int | None`, `color_hex: str`, `is_cut_off: bool`
- `find_beanie(pixels: NDArray[np.uint8]) -> BeanieShape`

**Method:** compare with the border colour in Lab, refine with GrabCut from a fixed seed, keep the largest part, fill holes. Work on a copy of at most 1,000 pixels on the long side, then scale the result back. The turn-up edge needs both a dark line and a wider lower part. The colour is the median inside the outline.

- [ ] **Tests:** a drawn beanie on a light and on a dark background is found within 2% of its true width and height; the fold is within 1% of the height; without a turn-up `fold_y` is `None`; the colour is within 5 per channel; touching the edge sets `is_cut_off`; two separate beanies, an empty background and a beanie close to the background colour raise `PhotoAnalysisError`; two runs are equal.
- [ ] **Implement, run all checks.** Commit: `feat(vision): find beanie outline, turn-up and colour`

### Task 2: Sizes and visible density

**Files:** create `vision_engine/density.py`, `vision_engine/beanie_photo.py`, `tests/test_density.py`, `tests/test_beanie_photo.py`; modify `docs/AI_ENGINE.md`, `CLAUDE.md`

**Produces:**
- `BeaniePhotoFindings`, frozen: `shape`, `visible_height_mm`, `turn_up_mm`, `columns_per_10cm`, `rows_per_10cm` (each `Decimal | None`), `notes: tuple[PhotoNote, ...]`
- `PhotoNote`: `CUT_OFF`, `NO_TURN_UP`, `COLUMNS_UNCLEAR`, `ROWS_UNCLEAR`
- `analyse_beanie_photo(image: LoadedImage, width_mm: Decimal) -> BeaniePhotoFindings`
- `overlay_png(image: LoadedImage, findings: BeaniePhotoFindings) -> bytes`: the photo with outline and turn-up edge

**Method:** density is measured at full resolution on several patches of the turn-up, or of the lower body when there is no turn-up. The strongest repeating frequency is taken from each patch. A value is given only when most patches agree within 5% and each repeat covers at least 3 pixels. These limits are first choices, to be adjusted with real photos and recorded.

- [ ] **Tests:** drawn fabric with 47 columns and 68 rows per 10 cm is measured within 3%; double the spacing is not reported as the result; blurred, plain and too small images give `None` and the matching note; patches that disagree give `None`; a cut-off beanie has no sizes or density; a width of 0 or less is rejected; the overlay has the photo's size.
- [ ] **Implement, run all checks, then run the private photos and report each result, including failures.** Commit: `feat(vision): estimate beanie size and knitting density`

## Not included
Motifs, crown seams, fabric structure, several beanies in one photo, and perspective correction.
