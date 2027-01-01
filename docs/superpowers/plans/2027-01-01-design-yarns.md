# Yarns of a Design: Implementation Plan

**Status:** completed on 2027-01-01 with option A. Added: yarns are tied to the motif colour, because the order of the colours can change. Changed: the image and number of colours are locked until the yarn details are removed, which is confirmed. The width stays free.

**Goal:** The technical sheet names the real yarns. Today the colours of a motif are called "Colour 1", "Colour 2", and the yarn code is always empty.

**Spec:** [Knit Engine](../../KNIT_ENGINE.md), colour reduction step 4: the user maps each result to a real yarn.

**Not in this plan:** yarn stock, suppliers, prices, yarn consumption, and matching a screen colour to a yarn automatically.

## Decision: where yarns are kept
| Option | For | Against |
|---|---|---|
| **A. In each design (recommended)** | Small change. Versions stay complete, and nobody must fill a list first | The same yarn is typed again in the next design |
| B. A yarn list of the company, chosen in each design | Typed once, same names everywhere | A new area with its own permissions; most useful when many designs exist. It can be added later on top of A |

## Constraints
- Name, code and screen colour may be given for each motif colour. What is not given stays as it is now and is shown as not stated.
- A screen colour is only for looking at. The product never claims that it matches the yarn.
- Changing a screen colour does not move any stitch.
- A new image, width or number of colours can change the colours, so the person is asked before named yarns are lost.
- Saved versions without yarns give exactly the same result as before.

## Tasks
Each task: tests first, then code, then all checks.

1. **Engine and settings.** A motif may state the yarn of each colour. Proves: too many yarns and repeated names are refused; name and code reach the grid data, sheet and preview.
2. **API.** The preview returns the yarns; versions store them.
3. **Design screen.** A yarn list with name, code and screen colour; also the code for a one-colour beanie.
4. **Finish.** Walk through with two people in both languages. Update the documents.

## Done when
A designer names the three yarns of the sample motif with their codes, and the technical sheet a technician downloads shows them.
