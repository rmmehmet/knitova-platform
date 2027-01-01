# Command-Line Tool Implementation Plan

> **For agentic workers:** use superpowers:executing-plans. Write tests first. Never commit; give the product owner the commands and one message per task.

**Goal:** Turn a flat motif image and a settings file into a handoff package with one command.

**Architecture:** A new package, `packages/pipeline`, connects the existing ones and contains no textile rules of its own. The API can later call the same function.

**Tech Stack:** Python 3.12 (`tomllib`, `argparse`), Pydantic, pytest, mypy, Ruff. No new dependencies.

**Spec:** [Phase 1 design](../specs/2026-12-26-phase-1-knit-core-design.md)

## Use
```bash
python -m pipeline bere.toml
```

```toml
title = "Çam ağaçlı bere"
image = "motif.png"              # next to this file
construction = "flat_seamed"     # or "seamless"
width_mm = 500
stitch_multiple = 4
seam_stitches_per_side = 1

[cuff]                           # leave out for a beanie without a cuff
height_mm = 60
knit = 2
purl = 2
color = 2                        # colour number on the technical sheet
gauge = { wales_per_10cm = 22, courses_per_10cm = 30, source = "estimated" }

[body]
height_mm = 150
back = "floats"                  # or "knitted"
motif_stitches = 25
placement = "repeated"           # or "centered"
max_colors = 3
gauge = { wales_per_10cm = 20, courses_per_10cm = 28, source = "user_confirmed" }

[[crown]]                        # repeat for each step
rows = 4
stitch_change = -16
color = 2

[limits]                         # leave out a limit to report it as not checked
max_colors_per_row = 3
max_float_stitches = 7
```

## Global Constraints
- The body sets the stitch count; the cuff uses the same count. Each section's height uses its own gauge.
- Colour numbers start at 1, most used in the motif first. The default is 1.
- The crown uses the body gauge.
- Nothing is changed silently: the command prints the calculated size and its difference, leftover repeats, problems and skipped checks.
- Messages are in Turkish by default; `--language en` gives English. Settings names stay in English.

## Review Focus
| Input | Expected | Pinned in |
|---|---|---|
| Misspelled or missing setting | Names the setting; no Python error trace | Task 2 |
| Colour number that the motif does not have | Says how many colours were found | Task 1 |
| Crown that narrows to zero or fewer stitches | Clear error | Task 1 |
| Image path outside the settings folder | Allowed: this is a local tool used by its owner | – |
| Output folder exists | Stops, and mentions `--overwrite` | Task 2 |

---

### Task 1: Build a beanie from settings

**Files:** create `packages/pipeline/pipeline/__init__.py`, `py.typed`, `settings.py`, `build.py`, `tests/test_build.py`, `README.md`; modify tool paths in `pyproject.toml`

**Produces:**
- `BeanieSettings`: frozen Pydantic model of the file above; rejects unknown names
- `SettingsError(Exception)`
- `BuildResult(pattern: BeaniePattern, size: PanelSize, leftover_stitches: int, leftover_rows: int)`
- `build_beanie(settings: BeanieSettings, pixels: NDArray[np.uint8]) -> BuildResult`

- [ ] **Tests:** the example gives 100 stitches, an 18-row cuff, a 42-row body and crown sections narrowing by 16; without a cuff the pattern starts with the body; cuff colour 2 is the second palette colour; colour 9 with 3 colours raises `SettingsError` mentioning 3; a crown reaching 0 stitches raises `SettingsError`; seamless with seam stitches is rejected.
- [ ] **Implement, run all checks.** Commit: `feat(pipeline): build beanie from settings`

### Task 2: The command

**Files:** create `pipeline/__main__.py`, `tests/test_command.py`, `fixtures/example/motif.png`, `fixtures/example/bere.toml`; modify `CLAUDE.md`, `README.md`

**Produces:** `main(arguments: Sequence[str] | None = None) -> int`: 0 on success, 1 on a problem the user can fix. Output goes to `output/<settings file name>` unless `--output` is given.

- [ ] **Tests:** the example writes a complete package and prints the size and skipped checks; misspelled setting, missing file, unreadable image, existing folder and a pattern with errors each return 1 with one clear message and no trace; `--overwrite` works; `--language en` prints English.
- [ ] **Implement, run all checks, run the example.** Commit: `feat(pipeline): add command-line tool`

The example motif is drawn for this project, so it is free to share.

## Not included
Photo analysis: it will later replace the flat image with a detected motif.
