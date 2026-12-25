# Stitch Calculation Implementation Plan

> **For agentic workers:** use superpowers:executing-plans, one task at a time. Stop after each task for the product owner's review and commit. Never commit yourself.

**Goal:** Calculate stitch and row counts from a finished size and a fabric gauge, and report the resulting size difference.

**Architecture:** A pure Python package, `knit_engine`, with immutable Pydantic models and one calculation function. It knows nothing about images, files, machines or the web.

**Tech Stack:** Python 3.12, Pydantic, pytest, Hypothesis, mypy, Ruff.

**Spec:** [Phase 1 design](../specs/2026-12-26-phase-1-knit-core-design.md) and [Knit Engine](../../KNIT_ENGINE.md)

## Where this fits
Each step gets its own short plan and review.

1. **Stitch and row calculation (this plan)**
2. Pattern model: palette, sections, grid
3. Validation: floats, colours per row, isolated stitches
4. Flat artwork to stitch grid
5. Export: grid image, data file, technical sheet, preview
6. Finding the beanie, colours and motif in a photo
7. Command-line tool from photo to package

Steps 1–5 work without photo analysis, so knitting errors and vision errors stay separate.

## Global Constraints
- The engine imports no web, database, AI, vision or manufacturer code.
- Same input always gives the same result.
- Names state units. Every gauge states its source.
- Round to the nearest whole number, halves up, then to the nearest allowed multiple, halves up.
- Never change a size silently: report the resulting size and the difference.
- Seam stitches are separate and visible, never part of `stitches`.
- Use `Decimal`, not `float`. For example, 187.5 mm at 18.4 wales is exactly 34.5 stitches, but `float` gives 34.4999… and rounds the wrong way.
- Input limits (5000 mm; 500 stitches or rows per 10 cm) only catch typing errors. They are not machine limits.

## Review Focus
| Input | Expected | Pinned in |
|---|---|---|
| Decimal gauge that lands exactly on a half | Rounds up correctly | Task 2 |
| Panel smaller than one stitch or one repeat | Clear error, not zero and not a silent enlargement | Task 2 |
| Zero, negative, NaN or infinite values | Rejected | Tasks 1, 2 |
| Misspelled setting name | Rejected, not ignored | Tasks 1, 2 |
| Gauge without a source | Rejected; never assumed confirmed | Task 1 |

---

### Task 1: Gauge

**Files:**
- Create: `packages/knit_engine/knit_engine/__init__.py`, `py.typed`, `gauge.py` in the same folder
- Create: `packages/knit_engine/tests/test_gauge.py`
- Modify: `pyproject.toml`, `CLAUDE.md` (test commands), `packages/knit_engine/README.md` (status)

**Produces:**
- `ValueSource(StrEnum)`: `ESTIMATED="estimated"`, `USER_CONFIRMED="user_confirmed"`, `DEFAULT="default"`
- `Gauge(wales_per_10cm: Decimal, courses_per_10cm: Decimal, source: ValueSource)`: frozen, rejects unknown fields, values above 0 and at most 500
- `Gauge.stitch_aspect_ratio -> Decimal`: stitch width ÷ height = courses ÷ wales

- [ ] **Step 1: Configure the tools** in `pyproject.toml`

```toml
[tool.pytest.ini_options]
pythonpath = ["packages/knit_engine"]
testpaths = ["packages"]

[tool.pyright]
extraPaths = ["packages/knit_engine"]
```

Add to `[tool.mypy]`: `mypy_path = "packages/knit_engine"` and `files = ["packages/knit_engine"]`.

- [ ] **Step 2: Write the failing tests**

```python
def test_aspect_ratio_describes_a_wide_stitch():
    gauge = Gauge(
        wales_per_10cm=Decimal("20"),
        courses_per_10cm=Decimal("28"),
        source=ValueSource.USER_CONFIRMED,
    )
    assert gauge.stitch_aspect_ratio == Decimal("1.4")

@pytest.mark.parametrize("value", ["0", "-1", "NaN", "Infinity", "501"])
def test_rejects_impossible_density(value): ...   # each field, raises ValidationError

def test_requires_a_source(): ...                 # source omitted, raises ValidationError
def test_rejects_unknown_fields(): ...            # extra key "wales", raises ValidationError
def test_cannot_be_changed_after_creation(): ...  # assignment raises ValidationError
```

- [ ] **Step 3: Run** `pytest`. Expected: fails because `knit_engine.gauge` does not exist.
- [ ] **Step 4: Implement** `gauge.py`.
- [ ] **Step 5: Run** `pytest`, `mypy`, `ruff check .`, `ruff format --check .`. Expected: all pass.
- [ ] **Step 6: Product owner reviews and commits:** `feat(knit): add gauge model`

### Task 2: Stitch and row calculation

**Files:**
- Create: `packages/knit_engine/knit_engine/errors.py`, `sizing.py` in the same folder
- Create: `packages/knit_engine/tests/test_sizing.py`

**Consumes:** `Gauge`, `ValueSource`

**Produces:**
- `KnitEngineError(Exception)`, `DimensionError(KnitEngineError)`
- `PanelRequest(width_mm: Decimal, height_mm: Decimal, stitch_multiple: int = 1, row_multiple: int = 1, seam_stitches_per_side: int = 0)`: frozen, rejects unknown fields; lengths above 0 and at most 5000; multiples at least 1; seam at least 0
- `PanelSize(stitches: int, rows: int, seam_stitches_per_side: int, width_mm: Decimal, height_mm: Decimal, width_difference_mm: Decimal, height_difference_mm: Decimal)`: frozen; sizes exclude the seam and are rounded to 0.01 mm; difference = result − request
- `PanelSize.total_stitches -> int`: stitches plus both seams
- `calculate_panel_size(request: PanelRequest, gauge: Gauge) -> PanelSize`

- [ ] **Step 1: Write the failing tests**

| Width × height (mm) | Wales × courses | Options | Expected |
|---|---|---|---|
| 500 × 50 | 20 × 28 | – | 100 × 14, differences 0 |
| 125 × 50 | 18 × 28 | – | 22.5 → 23 stitches, 127.78 mm, +2.78 |
| 187.5 × 50 | 18.4 × 28 | – | 34.5 → 35 stitches |
| 480 × 50 | 21 × 28 | stitch multiple 4 | 100 stitches, 476.19 mm, −3.81 |
| 110 × 50 | 20 × 28 | stitch multiple 4 | 22 is halfway → 24 stitches, +10.00 |
| 500 × 50 | 20 × 28 | 1 seam stitch per side | 100 stitches, 102 total, 500.00 mm |

Also test:
- Row multiple 4 on 50 mm at 28 courses: 14 is halfway → 16 rows, 57.14 mm, +7.14.
- 2 mm wide at 20 wales raises `DimensionError` naming `width_mm`.
- 50 mm wide at 20 wales with multiple 40 raises `DimensionError` naming `width_mm`.
- 1 mm high at 28 courses raises `DimensionError` naming `height_mm`.
- Lengths `0`, `-5`, `NaN`, `Infinity`, `5001`, multiple `0`, seam `-1` and unknown fields raise `ValidationError`.
- Property test, width 100–1000 mm, 10–80 wales, multiple 1–12: `stitches` is always divisible by the multiple, and the same request gives an equal result.

- [ ] **Step 2: Run** `pytest`. Expected: fails because `knit_engine.sizing` does not exist.
- [ ] **Step 3: Implement** `errors.py` and `sizing.py`. Raise `DimensionError` when either rounding step gives zero; include the requested value and the smallest repeat in the message.
- [ ] **Step 4: Run** `pytest`, `mypy`, `ruff check .`, `ruff format --check .`. Expected: all pass.
- [ ] **Step 5: Product owner reviews and commits:** `feat(knit): add stitch and row calculation`

## Not included
Rib edge stitches (for example "a multiple of 4, plus 2") and crown decreases. They need the factory's answer on beanie construction and a technician's review.
