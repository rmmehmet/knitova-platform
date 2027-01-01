# KNITOVA: working guide

## Overview
AI-assisted B2B platform that turns product photos and descriptions into validated, editable knitting designs. First product: beanies. First manufacturer: SHIMA SEIKI. First output: a **technician handoff** (stitch grid and technical sheet), not a machine program.

## Current status
- **Phase:** 1 (prove the knit core). Design approved 2026-12-26. The Knit Engine has the gauge model, the stitch and row calculation, the complete beanie pattern model, the pattern checks, artwork conversion and placement, and layers, turn-up and crown closing. The Vision Engine opens image files safely. The handoff package writes grid images, data, technical sheet and preview. The command-line tool builds a package from a settings file. A local API offers the same calculation to the web interface. The design screen, login, companies, roles, team, invitations, projects, design versions, motif corrections, yarn details, review notes, reference photos, machines, the activity log and the admin panel are real (D-013 to D-021). A design can name a machine and is checked against the needles and carriers the company entered (D-026). What is left of Phases 2 and 3 waits for outside answers; see the roadmap. Phase 4 has started: the AI Engine turns a typed description into proposed settings with a free local model (D-023) or Claude (D-022). Claude has no key and was never run. A marked beanie or motif on a photo is read by ordinary image processing (D-024); its accuracy is not measured.
- **Next:** the product owner opens the trial `.000` and `.DOT` files in KnitPaint (D-027); they are unverified and come from the command line or the design page (D-028). The `.dat` file (D-025) still waits for a sample. Also open: photos of a single beanie with counted stitches and of a patterned beanie, to measure the photo reading; an example package with questions for a technician, to close Phase 1.
- **Waiting on the factory** (the product owner for now): a small `.dat` file from KnitPaint, model name on the plate, number of carriers, which machine knits beanies. Stated: two "Shima 234 S" machines, gauge 10 and 12. Named but unconfirmed: "Knit Paint A52".

## Architecture
Photos and text → Vision/AI (proposes) → Design Spec (user confirms) → Knit Engine → Design IR → Validator → handoff export. Later: Design IR → Machine IR → manufacturer adapter. Details: `docs/ARCHITECTURE.md`.

## Directory structure
| Path | Purpose |
|---|---|
| `apps/web` | Next.js interface |
| `apps/api` | FastAPI backend |
| `packages/knit_engine` | Deterministic textile logic |
| `packages/handoff` | Technician handoff files |
| `packages/pipeline` | Settings file to handoff package; command-line tool |
| `packages/vision_engine` | Photo analysis |
| `packages/ai_engine` | Language to Design Spec |
| `packages/machine_engine` | Machine profiles and adapters |
| `infra` | Development database; later Docker and CI/CD |
| `fixtures` | Shareable test data |
| `output/` | Generated packages and development e-mails; git-ignored |
| `.env`, `.postgres/`, `.storage/` | Local passwords, database and uploaded photos; git-ignored |
| `private/` | Confidential factory files; git-ignored |
| `docs` | Project documents |

## Rules
1. Never invent machine specifications, file formats, compatibility or test results. Write "unconfirmed" and log an open item.
2. Never call an output machine-ready or production-ready without a recorded machine test.
3. AI output is a proposal. It must pass schema validation and user confirmation before reaching the Knit Engine.
4. The Knit Engine is deterministic and imports nothing from web, database, AI or adapter code.
5. Manufacturer-specific code stays inside its adapter.
6. Label each measurement `estimated` or `user_confirmed`.
7. Every tenant-owned query is scoped by company in the backend.
8. Label mocks as mocks in names and output.
9. Never commit secrets, factory programs, customer designs or vendor manuals.
10. Never commit or push. The product owner makes every commit; provide only the message and bash commands at each reviewable point.
11. Do not replace an approved technology or decision silently. Check `docs/DECISION_LOG.md` first.

## How we work
Small phases. The product owner approves each phase and every decision that affects architecture or product behaviour. Raise one decision at a time with options, trade-offs and a recommendation. When a decision changes, update the log and affected documents together. End each phase with: work done, files, decisions, test results, limitations, open items, next phase.

### Commit messages
English, [Conventional Commits](https://www.conventionalcommits.org) style:
- Subject: `type(scope): summary`, imperative, no full stop, at most 72 characters.
- Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`.
- Subject line only: short, plain, says what was done. No body, no trailers.
- Never mention phases, decision IDs or internal planning.
- One logical change per commit.

## Coding conventions
- Python: full type hints, strict type checking, Pydantic at boundaries, Ruff formatting.
- TypeScript: strict mode, no `any` without a reason in a comment.
- Names state units, for example `width_mm`, `courses_per_10cm`.
- Explicit domain errors; structured logs without secrets or customer content.
- Write tests first for textile, validation and authorization logic.

## Commands and tests
Python 3.12 in `.venv`, managed by uv. Run from the repository root in Git Bash.

```bash
source .venv/Scripts/activate   # activate the environment
py -3.11 -m uv sync             # install the exact versions in uv.lock
py -3.11 -m uv add <package>    # add a dependency
```

Build an example package in `output/`:

```bash
python knitova.py fixtures/example/plain.toml
python knitova.py fixtures/example/trial.toml --machine-trial 12 3 1 10   # untested .000 and .DOT
```

`start_api.py` also starts the local database (needs PostgreSQL installed, see `infra/README.md`).

Start the web interface at `http://localhost:3000` (two terminals):

```bash
python start_api.py
npx pnpm@12.31.0 --dir apps/web dev
```

Descriptions are read by the model that `KNITOVA_LOCAL_MODEL` in `.env` names; start Ollama first. Measure a model:

```bash
ollama serve
python evaluate_ai.py llama3.1:8b
```

Open the admin panel (`/admin`) to an existing account, or close it again with `remove`:

```bash
python platform_admin.py add <e-mail address>
```

Run all checks before handing work over (`pytest` needs the local database running):

```bash
pytest
mypy
ruff check .
ruff format --check .           # use "ruff format ." to fix
npx pnpm@12.31.0 --dir apps/web typecheck   # also: lint, test, build
```

On the current PC, uv is a module of Python 3.11 and Python 3.12 is stored in `C:\Users\<user>\.uv\python`. Set `UV_PYTHON_INSTALL_DIR` to that folder before recreating `.venv`.
