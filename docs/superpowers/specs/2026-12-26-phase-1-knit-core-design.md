# Phase 1 design: prove the knit core

**Status: APPROVED 2026-12-26.** Approach B is chosen (D-005). Acceptance needs the factory information (O-001, O-002, O-004, O-005).

## Why
The greatest product risk is whether a photo can become a pattern that a technician finds useful. This phase tests that before accounts and company features are built.

## Goal
From one real beanie photo, produce a handoff package that a technician accepts as a usable starting point.

**Not goals:** login, database, public deployment, pattern editing, language models, user-marked regions (Phase 2), combining several photos, machine files.

**Failure even if it runs:** the technician would rather redraw the pattern; the motif is distorted; or estimates look like facts.

## Beanie scope
Beanies in general (D-006): flat-knitted with a seam, or seamless; with or without a cuff. The pattern records which construction it uses. Crown shaping can be described, but is not calculated automatically. Textured stitches such as cables are excluded.

**Order (D-007):** plain, single-colour beanies first. For these, a photo can only suggest the outline, the turn-up proportion, the colour and the visible knitting density; size and structure come from the user, who also confirms the gauge. OpenCV alone is tried first, before any segmentation model. Motif extraction follows when photos of patterned beanies are available.

## Approaches
| | A. Assisted extraction | B. Automatic extraction (chosen) | C. Pattern without photo |
|---|---|---|---|
| How | User marks the motif's four corners; code straightens it and maps colours | Models find product and motif | User supplies flat artwork |
| For | Repeatable, testable; errors are easy to explain | Closest to the final vision | Simplest and most accurate |
| Against | One manual step; weak on strongly curved photos | Hard to tell vision errors from knitting errors | Does not test the photo idea |

**Chosen: B**, by the product owner. The architect had recommended A. To keep errors traceable, every stage saves its result, and flat artwork (C) can enter after the vision stage to test the knit stages alone. User marking (A) follows in Phase 2 for separate analysis of chosen regions.

**Where vision runs (architect's call):** locally, with a small pretrained segmentation model plus OpenCV. Photos stay on the computer, there is no per-image fee, and results are easier to repeat. A hosted vision model may understand complex scenes better, but needs an account, cost control and customer-data terms (O-008). It is reconsidered if local results are not good enough.

## Behaviour
**Input:** one front photo showing one beanie laid reasonably flat; a settings file with finished size, seam allowance, gauge and its source, number of colours, section heights, repeat, and validation limits.

1. Check and re-encode the image.
2. Find the beanie, then separate cuff, body and crown.
3. Straighten the body and find its colours, motif and any repeat. Record a confidence for each finding.
4. Calculate stitches and rows from size and gauge.
5. Resample using stitch proportions, reduce colours, and build the grid.
6. Place the motif as detected: once, centred or repeated. Settings can override this.
7. Create cuff, body and crown sections in the Design IR.
8. Validate, then export. Errors stop the export.

**Output:** grid image, Design IR, technical sheet, and a local HTML page showing the original, detected areas, straightened body, pattern and messages.

```
photo.jpg + settings.json
        ↓
Found     beanie, cuff, body   motif: repeating   confidence: medium
Pattern   100 × 84   3 colours   gauge: user confirmed
WARNING   FLOAT_TOO_LONG   row 31, stitches 12–21
NOT CHECKED   machine limits: no verified machine profile
        ↓
grid.png · design.json · technical-sheet.pdf · preview.html
```
This is an illustration, not a real result.

## Structure
- `packages/vision_engine`: image checks, segmentation, straightening, colour, motif and repeat detection.
- `packages/knit_engine`: calculations, Design IR, validation.
- Exporters in a separate module that reads only the Design IR and validation report.
- A command-line tool connecting them.

## Errors
Unreadable images, no beanie or several beanies found, impossible sizes and missing gauge give a specific message and no output. Low confidence produces a clearly marked warning, never a silent guess. Existing output is not overwritten without an explicit option.

## Tests
- Known calculations, including 500 × 50 mm at 20 × 28 gauge = 100 × 14.
- Synthetic images with known colours and asymmetrical motifs, to catch mirroring and distortion.
- Vision tests on permitted photos with known areas and colours, reported separately from knit tests.
- Validation cases at, below and above every limit.
- Same input, settings and model version give the same Design IR on the same computer.
- Exported image matches the IR cell by cell.

## Acceptance
1. Automated tests pass.
2. One permitted factory beanie is automatically processed from photo to package.
3. The result is compared with the factory's original pattern, and differences are recorded.
4. The technician tries importing or using the grid in the actual software.
5. The technician records: usable, usable after corrections (listed), or not usable.

"Not usable" is a valid finding. It would lead to a review of the approach before Phase 2.

## Left to the builder
The segmentation model (commercial licence required), libraries for PDF and the command line, internal class design, and page styling, within the approved stack and rules.
