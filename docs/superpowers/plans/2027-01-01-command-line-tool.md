# Command-Line Tool Implementation Plan

> **For agentic workers:** use superpowers:executing-plans. Write tests first. Never commit; give the product owner the commands and one message per task.

**Goal:** Turn a settings file, with or without a flat motif image, into a handoff package with one command.

**Architecture:** A new package, `packages/pipeline`, connects the existing ones and contains no textile rules of its own. The API can later call the same function.

**Tech Stack:** Python 3.12 (`tomllib`, `argparse`), Pydantic, pytest, mypy, Ruff. No new dependencies.

**Spec:** [Phase 1 design](../specs/2026-12-26-phase-1-knit-core-design.md)

**Updated 2027-01-01** for plain beanies, layers, turn-up and crown closing. Built before photo analysis at the product owner's request.

## Use
```bash
python knitova.py fixtures/example/plain.toml
```

A plain, double-layer beanie:
```toml
title = "Düz bere"
construction = "flat_seamed"     # or "seamless"
layers = 2                       # 1 or 2
width_mm = 400                   # whole fabric, without seams
turn_up_mm = 70                  # leave out if there is none
# crown_closing = { kind = "darts", count = 4, height_mm = 90 }   # or "gathered", "seam"

[[colors]]
name = "Lacivert"
display_hex = "#1B2A49"

[body]
height_mm = 600                  # whole fabric; for two layers, both together
structure = { kind = "plain" }   # or { kind = "rib", knit = 2, purl = 2 }
gauge = { wales_per_10cm = 40, courses_per_10cm = 60, source = "estimated" }
```

A patterned beanie has `[motif]` instead of `[[colors]]`, and may have `[cuff]`, `[[crown]]` and `[limits]`. See `fixtures/example/motif.toml`.

## Global Constraints
- The body sets the stitch count; the cuff uses the same count. Each section's height uses its own gauge.
- Colour numbers start at 1. With a motif, the most used colour is 1.
- Layers and structure must be stated. An unstated crown closing is shown as not stated.
- Two layers are folded at the middle, so the row count is even. Two layers with a separate cuff or shaped crown are refused until a real example shows where the fold lies.
- Nothing is changed silently: the command prints each calculated size and its difference, leftover repeats, problems and skipped checks.
- Messages are in Turkish by default; `--language en` gives English. Settings names stay in English.

## Review Focus
| Input | Expected | Pinned in |
|---|---|---|
| Misspelled or missing setting | Names the setting; no Python error trace | Task 2 |
| Colour number that does not exist | Says how many colours there are | Task 1 |
| Crown that narrows to zero or fewer stitches | Clear error | Task 1 |
| Typing error that gives a huge grid | Refused before any work is done | Task 1 |
| Turn-up longer than a layer | Clear error | Task 1 |
| Output folder exists | Stops, and mentions `--overwrite` | Task 2 |

---

### Task 1: Build a beanie from settings

**Files:** create `packages/pipeline/` with `settings.py`, `build.py`, `texts.py`, `tests/test_build.py`, `README.md`; modify tool paths in `pyproject.toml` and the module table in `docs/ARCHITECTURE.md`

**Produces:**
- `BeanieSettings`: frozen Pydantic model of the file above; rejects unknown names
- `SettingsError(problem: Problem, **values)`: `text(language)` gives the message
- `BuildResult(pattern, sizes: tuple[SectionSize, ...], leftover_stitches, leftover_rows)`
- `build_beanie(settings, pixels=None, language=Language.TR) -> BuildResult`

- [ ] **Tests, implement, run all checks.** Commit: `feat(pipeline): build beanie from settings`

### Task 2: The command

**Files:** create `pipeline/command.py`, `tests/test_command.py`, `knitova.py`, `fixtures/example/`; modify `CLAUDE.md`, `README.md`, `fixtures/README.md`

**Produces:** `main(arguments: Sequence[str] | None = None) -> int`: 0 on success, 1 on a problem the user can fix. Output goes to `output/<settings file name>` unless `--output` is given. `knitova.py` runs it from the repository without installing anything.

- [ ] **Tests, implement, run all checks and both examples.** Commit: `feat(pipeline): add command-line tool`

The example motif is drawn for this project, so it is free to share.

## Not included
Photo analysis: it will later fill in the colour, turn-up and estimated gauge.
