# Plain Beanie Implementation Plan

> **For agentic workers:** use superpowers:executing-plans. Write tests first. Never commit; give the product owner the commands and one message per task.

**Goal:** Describe a plain beanie with a turned-up edge and a closed crown, and show both to the technician.

**Architecture:** Two additions to `BeaniePattern`. Neither changes the stitch grid: folding and sewing happen after knitting. The handoff package displays them.

**Tech Stack:** Python 3.12, Pydantic, ReportLab, pytest, mypy, Ruff. No new dependencies.

**Spec:** [Phase 1 design](../specs/2026-12-26-phase-1-knit-core-design.md) and [Knit Engine](../../KNIT_ENGINE.md)

## What the reference photos suggest
Six photos show single-colour beanies. These are observations, not confirmed facts (O-011):
- A wide turn-up that looks like the same fabric as the body.
- A line from the top centre downwards, which may be a seam or a dart.
- Fine vertical columns. The exact structure cannot be identified from the photos.

## Global Constraints
- Nothing is assumed when it is not stated. An unstated crown closing is shown as "not stated".
- The turn-up is part of the knitted rows, so it is never added to the size a second time.
- Values the user has not given are not estimated from the photos.

## Decisions in this plan
- **The turn-up is a number of rows, not a section.** It is the same fabric, folded. A separate cuff section stays available for ribbed cuffs.
- **Crown closing is an instruction for after knitting.** Crown sections still describe narrowing done on the machine. Both can be used together.
- **The format version becomes `0.2`.** Files with version `0.1` are rejected. Only sample output exists, so nothing needs converting.

## Review Focus
| Input | Expected | Pinned in |
|---|---|---|
| Turn-up as long as the whole beanie | Rejected | Task 1 |
| Several darts without a count, or a count for a gathered crown | Rejected | Task 1 |
| Crown closing not stated | Clearly shown, not left out | Task 2 |
| Turn-up crossing from a cuff into the body | Allowed, and marked at the right row | Tasks 1, 2 |
| Version `0.1` file | Rejected with the version named | Task 1 |

---

### Task 1: Turn-up and crown closing in the pattern

**Files:**
- Create: `packages/knit_engine/knit_engine/finishing.py`, `packages/knit_engine/tests/test_finishing.py`
- Modify: `pattern.py`, `tests/test_pattern.py`, `docs/KNIT_ENGINE.md`

**Produces:**
- `CrownClosing`, a union chosen by `kind`:
  - `Darts(kind="darts", count: int, height_mm: Decimal)`: sewn darts; count at least 1, height above 0 and at most 500 (a typing check, not a technical limit)
  - `Gathered(kind="gathered")`: top edge drawn together
  - `Seam(kind="seam")`: top edge sewn closed
- `BeaniePattern.turn_up_rows: int = 0`: first rows knitted that are folded outwards; at least 0 and fewer than `total_rows`
- `BeaniePattern.crown_closing: CrownClosing | None = None`: `None` means not stated
- `schema_version: Literal["0.2"]`

- [ ] **Tests:** 20 turn-up rows on a 78-row body are accepted; 78 and −1 are rejected; a turn-up longer than the cuff section is accepted; each closing survives saving and reading; `Darts` with count 0, height 0 or no count is rejected; `Gathered` with a count is rejected; the default closing is `None`; version `0.1` is rejected.
- [ ] **Implement, run all checks.** Commit: `feat(knit): add turn-up and crown closing`

### Task 2: Show them in the handoff package

**Files:** modify `handoff/texts.py`, `content.py`, `preview.py`, their tests, and `docs/MACHINE_INTEGRATION.md`

**Changes:**
- Facts on the sheet and preview: turn-up rows with calculated height in mm, and the crown closing. Turkish words: "Kıvrım", "Tepe kapatma", "pens", "büzgü", "dikiş", "belirtilmedi".
- Turn-up height adds up the rows of each section it covers, using that section's own gauge.
- The preview marks the fold with a dashed line and a label. Section images stay one pixel per stitch and unmarked.
- A note says the beanie is drawn unfolded.

- [ ] **Tests:** 20 rows at 28 rows per 10 cm are shown as 71,4 mm; a turn-up over two sections with different gauges adds both parts; four darts of 90 mm appear in both languages; an unstated closing shows "belirtilmedi"; without a turn-up there is no fold line; the fold line sits at 20/78 of the height from the bottom; `01-body.png` is the same with and without a turn-up.
- [ ] **Implement, run all checks, view the sheet and preview of a plain beanie.** Commit: `feat(handoff): show turn-up and crown closing`

## After this plan
Photo analysis of plain beanies: outline, turn-up proportion and colour. It needs photos with one beanie each, taken from directly above, and the measurements of at least one of them.
