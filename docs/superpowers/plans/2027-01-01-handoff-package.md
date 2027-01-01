# Handoff Package Implementation Plan

> **For agentic workers:** use superpowers:executing-plans. Write tests first. Never commit; give the product owner the commands and one message per task.

**Goal:** Save a checked pattern as a folder that a knitting technician can use.

**Architecture:** A new package, `packages/handoff`, reads only a `BeaniePattern` and its `ValidationReport`. The Knit Engine does not know it exists.

**Tech Stack:** Python 3.12, Pillow, ReportLab, pytest, mypy, Ruff.

**Spec:** [Phase 1 design](../specs/2026-12-26-phase-1-knit-core-design.md) and [Machine integration](../../MACHINE_INTEGRATION.md)

## Result
```
my-beanie/
├─ 01-cuff.png  02-body.png  03-crown.png   one pixel per stitch
├─ design.json                              the complete pattern
├─ technical-sheet.pdf                      for the technician
└─ preview.html                             opens in any browser
```

## Global Constraints
- The sheet and preview always state: "Requires technician review – not a machine program." In Turkish: "Teknisyen kontrolü gerekir – makine programı değildir."
- Every gauge shows whether it is estimated, default or confirmed.
- Checks that did not run are listed as not checked.
- A report with an error produces no package.
- Existing output is not overwritten without an explicit option.
- PNG is provisional until the factory confirms what its software can open.

## Decisions in this plan
- **One image per section.** Sections can have different widths; joining them would need filler pixels that look like stitches.
- **Turkish by default, English on request.** Only the sheet and preview are translated; file names, codes and data stay in English.
- **DejaVu Sans is included in the package.** ReportLab's standard fonts lack letters such as ş, ğ and ı. The font's licence allows redistribution and is stored beside it.

## Review Focus
| Input | Expected | Pinned in |
|---|---|---|
| Turkish letters in yarn names | Correct in PDF and preview | Tasks 2, 3 |
| A yarn name containing HTML | Shown as text, never run | Task 3 |
| Thousands of problem locations | Count and first ten shown; the sheet stays short | Task 2 |
| Saving fails halfway | No partial package is left that looks complete | Task 3 |
| Report made for a different pattern | Cannot happen: the package function runs the checks itself | Task 3 |

---

### Task 1: Section images

**Files:** create `packages/handoff/handoff/__init__.py`, `py.typed`, `grid_image.py`, `packages/handoff/tests/test_grid_image.py`, `packages/handoff/README.md`; modify tool paths in `pyproject.toml`

**Produces:** `section_png(section: Section, palette: Palette) -> bytes`

- [ ] **Tests:** the image is indexed-colour with width = stitches and height = rows; pixel values equal the cells, with row 0 at the bottom; palette entries equal the yarn colours in order; an asymmetrical motif is not mirrored; more than 256 palette colours raise `ValueError`.
- [ ] **Implement, run all checks.** Commit: `feat(handoff): export section grid images`

### Task 2: Technical sheet

**Files:** create `handoff/texts.py`, `handoff/technical_sheet.py`, `handoff/fonts/`, `tests/test_technical_sheet.py`

**Produces:**
- `Language(StrEnum)`: `TR="tr"`, `EN="en"`
- `technical_sheet_pdf(pattern: BeaniePattern, report: ValidationReport, title: str, language: Language = Language.TR) -> bytes`

**Contents:** title and review notice; construction and seam stitches; for each section its structure, stitches, rows, gauge with source, calculated width and height, and shaping; yarns with colour sample, hex and reference; stitches per colour; problems; checks not run. Rows and stitches are shown counted from 1.

- [ ] **Tests:** text read back from the PDF contains the notice, counts, sizes, Turkish yarn name and each problem; every check code has a text in both languages; 5000 locations show the count and ten entries; the same input gives identical bytes.
- [ ] **Implement, run all checks, view the rendered page.** Commit: `feat(handoff): add technical sheet`

Reading the PDF back in tests needs `pypdf` as a development dependency.

### Task 3: Preview and package folder

**Files:** create `handoff/preview.py`, `handoff/package.py`, `tests/test_preview.py`, `tests/test_package.py`; modify `docs/MACHINE_INTEGRATION.md`, `docs/ARCHITECTURE.md`, `CLAUDE.md`

**Produces:**
- `preview_html(pattern, report, title: str, language: Language = Language.TR) -> str`: one file without external resources or scripts; stitches drawn with their real proportions
- `ExportBlockedError(Exception)` carrying the report
- `write_package(pattern: BeaniePattern, limits: ValidationLimits, folder: Path, title: str, language: Language = Language.TR, overwrite: bool = False) -> ValidationReport`

- [ ] **Tests:** all files exist and `design.json` reads back as the same pattern; a pattern with an error raises `ExportBlockedError` and creates nothing; an existing folder raises `FileExistsError` and stays unchanged; `overwrite=True` replaces only files this package writes; a failure while writing leaves no target folder; HTML in names is escaped.
- [ ] **Implement, run all checks, open the preview.** Commit: `feat(handoff): write handoff package`

## Not included
Photo views in the preview (added with photo analysis), machine files, and editing.
