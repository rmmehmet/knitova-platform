# Motif Editor: Implementation Plan

**Status:** completed on 2027-01-01 with option A. Changed: instead of a question, the image, width and number of colours are locked until the corrections are removed, which is confirmed. Konva.js was not needed (D-018).

**Goal:** A designer corrects the motif stitch by stitch in the browser. Today the engine turns the image into stitches, and a wrong stitch can only be fixed by changing the image.

**Spec:** [Roadmap](../../DEVELOPMENT_ROADMAP.md) Phase 2, [Knit Engine](../../KNIT_ENGINE.md).

**Not in this plan:** stitch types other than colour (cables, tucks, transfers), editing plain beanies, and drawing a motif without an image to start from.

## Decision: what is edited
| Option | For | Against |
|---|---|---|
| **A. One motif; the change appears in every repeat (recommended)** | A small grid that works on a phone. Repeats stay equal, and a new fabric size keeps the corrections | One single repeat cannot be different |
| B. Every stitch of the whole fabric | Full freedom | A new size or gauge moves the stitches, so corrections would be lost or land in the wrong place |

## Constraints
- The engine makes the first grid from the image. After the first correction, the corrected grid is part of the design version, and the image stays for reference.
- Changing the motif width or number of colours makes a new grid. The person is asked before corrections are lost.
- The Knit Engine checks a corrected grid with the same rules: palette, floats, isolated stitches, colours per row. The browser calculates nothing.
- Saved versions without corrections give exactly the same result as before.
- Saving, conflicts and permissions work as they do for other settings.
- The approved canvas library (Konva.js) is used only if the speed test needs it; a smaller solution is reported first.

## Tasks
Each task: tests first, then code, then all checks.

1. **Engine and settings.** A motif may carry its own grid of palette colours. Proves: wrong sizes and unknown colours are refused; old settings give the same package.
2. **API.** The preview returns the motif grid; versions store and return corrections.
3. **Editor.** Choose a colour, paint, fill an area, undo, redo, zoom; mouse, touch and keyboard. Stitches keep their real proportions. Proves: a motif of 200 by 200 stitches stays smooth.
4. **Finish.** Walk through with two people in both languages. Update the documents.

## Done when
A designer corrects three stitches of the sample motif, saves, and a technician downloads a package whose grid contains exactly those corrections.
