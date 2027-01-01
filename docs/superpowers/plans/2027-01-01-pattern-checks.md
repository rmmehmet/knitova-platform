# Pattern Checks Implementation Plan

> **For agentic workers:** use superpowers:executing-plans, one task at a time. Stop after each task for the product owner's review and commit. Never commit yourself.

**Goal:** Report what may make a valid pattern hard or impossible to knit, where it is, and what to do about it.

**Architecture:** One pure function takes a `BeaniePattern` and the user's limits and returns a report. It never changes the pattern.

**Tech Stack:** Python 3.12, Pydantic, pytest, mypy, Ruff.

**Spec:** [Phase 1 design](../specs/2026-12-26-phase-1-knit-core-design.md) and [Knit Engine](../../KNIT_ENGINE.md)

## Global Constraints
- The engine imports no web, database, AI, vision or manufacturer code.
- Same pattern and limits always give the same report, in the same order.
- Errors block export. Warnings appear on the technical sheet.
- A check that did not run is reported as **not checked**, never as passed.
- Rows and stitches in the report are counted from 0, as in the grid. Interfaces convert them for people.

## Decisions in this plan
- **No built-in limits.** The right float length and colour count depend on yarn and machine, which are not known yet. If the user gives no limit, that check is reported as not checked.
- **One message per problem and section, with all its locations.** A noisy image could otherwise give thousands of messages.
- **Rib that does not fit the width is a warning.** Flat ribs often have deliberate edge stitches.

| Code | Severity | Found when |
|---|---|---|
| `TOO_MANY_COLORS` | Error | A row uses more colours than the limit |
| `COLORS_NEED_JACQUARD` | Error | A plain or rib row uses more than one colour |
| `FLOAT_TOO_LONG` | Warning | A float in jacquard with a floating back is longer than the limit |
| `ISOLATED_STITCH` | Warning | No stitch directly left, right, above or below has the same colour |
| `RIB_REPEAT` | Warning | Section width is not a multiple of knit + purl |
| `GAUGE_NOT_CONFIRMED` | Warning | The gauge source is not `user_confirmed` |

## Review Focus
| Input | Expected | Pinned in |
|---|---|---|
| No limits given | Listed as not checked, not passed | Tasks 1, 2 |
| Value exactly at the limit | No message | Tasks 1, 2 |
| Seamless section with a float across the edge | Found as one float | Task 2 |
| Flat section, colour absent near an edge | No float reported there | Task 2 |
| Section one stitch wide or one row high | No crash and no stitch compared with itself | Task 2 |

---

### Task 1: Report and basic checks

**Files:**
- Create: `packages/knit_engine/knit_engine/validation.py`, `packages/knit_engine/tests/test_validation.py`

**Consumes:** `BeaniePattern`, `Construction`, `Section`, `SectionKind`, `Rib`, `Jacquard`, `JacquardBack`, `ValueSource`

**Produces:**
- `Severity(StrEnum)`: `ERROR="error"`, `WARNING="warning"`
- `CheckCode(StrEnum)`: the six codes above, plus `MACHINE_LIMITS`; each value equals its name
- `Location(row: int, first_stitch: int, last_stitch: int)`: in a seamless section, `last_stitch` may be smaller than `first_stitch` when the range crosses the edge
- `Message(code: CheckCode, severity: Severity, section_index: int, section_kind: SectionKind, explanation: str, suggestion: str, locations: tuple[Location, ...] = ())`
- `ValidationLimits(max_colors_per_row: int | None = None, max_float_stitches: int | None = None)`: colours at least 1, float at least 0
- `ValidationReport(messages: tuple[Message, ...], not_checked: tuple[CheckCode, ...])` and `ValidationReport.can_export -> bool`, true when there is no error
- `validate_pattern(pattern: BeaniePattern, limits: ValidationLimits) -> ValidationReport`

All models are frozen and reject unknown fields. Messages are ordered by section, then by the table above. `MACHINE_LIMITS` is always in `not_checked` until verified machine profiles exist.

- [ ] **Step 1: Write the failing tests**
  - A clean pattern with a colour limit gives no messages and `can_export` is true.
  - Three colours in rows 1 and 3, limit 2: one `TOO_MANY_COLORS` error with exactly those two rows, each covering the full width; `can_export` is false. Limit 3: no message.
  - Two colours in a plain row, and in a rib row: `COLORS_NEED_JACQUARD`. Single-colour rows that change colour between rows (stripes): no message.
  - 2×2 rib on 8 stitches: no message. On 10 stitches: `RIB_REPEAT` warning, and `can_export` stays true.
  - Gauge `estimated` and `default`: `GAUGE_NOT_CONFIRMED`. `user_confirmed`: no message.
  - No colour limit: `TOO_MANY_COLORS` is in `not_checked`. `MACHINE_LIMITS` is always there.
  - Limits `max_colors_per_row=0` and `max_float_stitches=-1` are rejected.
- [ ] **Step 2: Run** `pytest`. Expected: fails because `knit_engine.validation` does not exist.
- [ ] **Step 3: Implement** the models and the four checks that need no neighbouring stitches. Until Task 2, `FLOAT_TOO_LONG` and `ISOLATED_STITCH` are always listed in `not_checked`.
- [ ] **Step 4: Run** `pytest`, `mypy`, `ruff check .`, `ruff format --check .`. Expected: all pass.
- [ ] **Step 5: Product owner reviews and commits:** `feat(knit): add pattern validation report`

### Task 2: Floats and isolated stitches

**Files:**
- Modify: `packages/knit_engine/knit_engine/validation.py`, `packages/knit_engine/tests/test_validation.py`
- Modify: `docs/KNIT_ENGINE.md` (checks table), `CLAUDE.md` and `packages/knit_engine/README.md` (status)

**Float rule:** in each row and for each colour used in it, count the stitches between one use and the next. In a seamless section the last use is followed by the first, across the edge. In a flat section, stitches before the first use and after the last use are not floats.

- [ ] **Step 1: Write the failing tests**

| Row | Construction | Limit | Expected float locations |
|---|---|---|---|
| `0 1 1 1 0 0` | flat | 3 | none |
| `0 1 1 1 0 0` | flat | 2 | 1–3 |
| `0 1 1 1 0 0` | seamless | 2 | 1–3 and 4–0 |
| `0 0 1 0 0 0` | flat | 2 | none |
| `0 0 1 0 0 0` | seamless | 4 | 3–1 |

  Also test:
  - The same row with a knitted jacquard back gives no float message.
  - No float limit, with a floating back: `FLOAT_TOO_LONG` is in `not_checked`. If no section has a floating back, it is not listed, because there is nothing to check.
  - A single `1` in the middle of a 3 × 3 grid of `0`: one isolated stitch, at row 1, stitch 1.
  - One row `1 0 1`: three isolated stitches when flat; only stitch 1 when seamless.
  - A vertical line one stitch wide: no message.
  - A seamless section of one stitch and one row: its only stitch is isolated, without an error.
  - `ISOLATED_STITCH` is no longer in `not_checked`.
- [ ] **Step 2: Run** `pytest`. Expected: the new tests fail because both checks are missing.
- [ ] **Step 3: Implement** both checks and update the documents. Neighbours are compared within one section only.
- [ ] **Step 4: Run** `pytest`, `mypy`, `ruff check .`, `ruff format --check .`. Expected: all pass.
- [ ] **Step 5: Product owner reviews and commits:** `feat(knit): detect long floats and isolated stitches`

## Needs a technician's review
- Whether these rules match how the target machine carries yarn, especially for seamless knitting.
- Sensible limits for the yarns in use.

## Not included
Automatic correction, needle and carrier limits, and floats between rows.
