# Pattern Model Implementation Plan

> **For agentic workers:** use superpowers:executing-plans, one task at a time. Stop after each task for the product owner's review and commit. Never commit yourself.

**Goal:** Represent a complete beanie design: its colours, sections, and the colour of every stitch.

**Architecture:** Immutable Pydantic models in `knit_engine`. They reject contradictory data when created, and can be saved to JSON and read back unchanged. Knitting-quality checks, such as long floats, come in the next plan.

**Tech Stack:** Python 3.12, Pydantic, pytest, mypy, Ruff.

**Spec:** [Phase 1 design](../specs/2026-12-26-phase-1-knit-core-design.md) and [Knit Engine](../../KNIT_ENGINE.md)

## Global Constraints
- The engine imports no web, database, AI, vision or manufacturer code.
- All models are frozen and reject unknown fields.
- Row 0 is the first row knitted. Column 0 is the left edge seen from the technical face.
- Construction is always stated, never assumed: `flat_seamed` or `seamless`.
- Width changes between sections are explicit, never inferred.
- Seam stitches are not part of the grid.

## Decisions in this plan
- **Each section has its own gauge.** A ribbed cuff and a jacquard body usually have different stitch densities, so one gauge for the whole beanie would give wrong heights. This refines the single `gauge` field in the draft Design IR.
- **Cuff and crown are optional.** Exactly one body is required. The crown may have several sections, so stepped decreases can be described.
- **Provenance** (source image and settings) is added when images are first processed.

## Review Focus
| Input | Expected | Pinned in |
|---|---|---|
| Rows of different lengths, or an empty grid | Rejected | Task 1 |
| A cell using a colour missing from the palette, including −1 | Rejected, naming the section | Task 2 |
| Neighbouring sections with different widths and no stated shaping | Rejected, giving both widths | Task 2 |
| A file from an unknown schema version | Rejected, not guessed | Task 2 |
| An asymmetrical motif | Never mirrored; only the display order is flipped | Task 1 |

---

### Task 1: Colours, structures and sections

**Files:**
- Create: `packages/knit_engine/knit_engine/palette.py`, `structure.py`, `section.py`
- Create: `packages/knit_engine/tests/test_section.py`, `test_palette.py`

**Consumes:** `Gauge`

**Produces:**
- `YarnColor(name: str, display_hex: str, yarn_reference: str | None = None)`: name not blank; hex like `#1A2B3C`, stored in upper case
- `Palette(colors: tuple[YarnColor, ...])`: at least one colour, names unique ignoring case; a cell value is the position in this list
- `Plain(kind="plain")`, `Rib(kind="rib", knit: int, purl: int)` with both at least 1, `Jacquard(kind="jacquard", back: JacquardBack)`; `Structure` is their union, chosen by `kind`
- `JacquardBack(StrEnum)`: `FLOATS="floats"`, `KNITTED="knitted"`
- `SectionKind(StrEnum)`: `CUFF="cuff"`, `BODY="body"`, `CROWN="crown"`
- `Shaping(stitch_change: int, description: str)`: change not 0, description not blank
- `Section(kind: SectionKind, structure: Structure, gauge: Gauge, cells: tuple[tuple[int, ...], ...], shaping_from_previous: Shaping | None = None)`: grid is rectangular and not empty, cells at least 0
- `Section.stitches -> int`, `Section.rows -> int`, `Section.display_rows() -> tuple[tuple[int, ...], ...]` with the last knitted row first

- [ ] **Step 1: Write the failing tests**

```python
def test_display_puts_the_first_knitted_row_at_the_bottom():
    section = make_section(cells=((0, 1, 1), (0, 0, 1)))
    assert (section.stitches, section.rows) == (3, 2)
    assert section.display_rows() == ((0, 0, 1), (0, 1, 1))
```

Also test: `#1a2b3c` becomes `#1A2B3C`; `red`, `#12345` and a blank name are rejected; `Red` and `red` together are rejected; an empty palette is rejected; `Rib(knit=0, purl=2)` is rejected; an unknown structure kind is rejected; grids `()`, `((),)`, `((0, 1), (0,))` and `((-1,),)` are rejected; `Shaping` with change 0 is rejected.

- [ ] **Step 2: Run** `pytest`. Expected: fails because the modules do not exist.
- [ ] **Step 3: Implement** the three files.
- [ ] **Step 4: Run** `pytest`, `mypy`, `ruff check .`, `ruff format --check .`. Expected: all pass.
- [ ] **Step 5: Product owner reviews and commits:** `feat(knit): add palette and section models`

### Task 2: Complete pattern

**Files:**
- Create: `packages/knit_engine/knit_engine/pattern.py`, `packages/knit_engine/tests/test_pattern.py`
- Modify: `docs/KNIT_ENGINE.md` (Design IR table), `CLAUDE.md` and `packages/knit_engine/README.md` (status)

**Consumes:** everything from Task 1

**Produces:**
- `Construction(StrEnum)`: `FLAT_SEAMED="flat_seamed"`, `SEAMLESS="seamless"`
- `BeaniePattern(schema_version: Literal["0.1"] = "0.1", construction: Construction, seam_stitches_per_side: int = 0, palette: Palette, sections: tuple[Section, ...])`
- `BeaniePattern.total_rows -> int`
- JSON through Pydantic: `model_dump_json()` and `model_validate_json()`

**Rules checked on creation:**
1. Sections run in knitting order: at most one cuff, then one body, then any number of crown sections.
2. Every cell refers to a palette colour.
3. The first section has no `shaping_from_previous`.
4. For each later section, `stitches` equals the previous section's `stitches` plus the stated change, or the same number if no shaping is stated.
5. A seamless pattern has 0 seam stitches; a seam value is never negative.

- [ ] **Step 1: Write the failing tests**
  - Valid: body only; cuff and body; cuff, body and two crown sections of 8, 8, 6 and 4 stitches with changes of −2 and −2. `total_rows` is the sum of the section rows.
  - Rejected: no body; two bodies; crown before body; colour index 2 with two colours, error contains `body`; widths 8 then 6 without shaping, error contains `8` and `6`; stated change −1 for 8 then 6; shaping on the first section; seamless with 1 seam stitch.
  - JSON: reading a saved pattern gives an equal pattern, for both constructions.
  - JSON with `schema_version` `"9.9"` is rejected.
- [ ] **Step 2: Run** `pytest`. Expected: fails because `knit_engine.pattern` does not exist.
- [ ] **Step 3: Implement** `pattern.py` and update the documents.
- [ ] **Step 4: Run** `pytest`, `mypy`, `ruff check .`, `ruff format --check .`. Expected: all pass.
- [ ] **Step 5: Product owner reviews and commits:** `feat(knit): add beanie pattern model`

## Not included
Per-stitch structures such as cables, automatic crown calculation, floats and colours-per-row checks, and image import or export.
