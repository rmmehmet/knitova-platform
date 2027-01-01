# Describe a Beanie Implementation Plan

> **For agentic workers:** use superpowers:executing-plans. Write tests first. Never commit; give the product owner the commands and one message per task.

**Status:** done. Read by a free local model since D-023; Claude was never run, because it needs a key (D-022).

**Changed while building:**
- Out-of-range values and quotes that are not in the description are listed as `unclear` instead of failing the whole proposal.
- A length for the finished beanie uses the current number of layers when the description states none. It can only be accepted together with that number of layers.
- Words that no setting covers are shown as `other_wishes`.
- Colour and structure are not offered for a design with a motif, nor the height for one with a separate cuff or crown.
- The address uses the company's id, like the other addresses, not its short name.
- `GET` on the same address says whether a key exists.
- Every request counts towards the daily limit, also a failed one.

**Goal:** A designer writes what they want in Turkish or English. KNITOVA proposes the design settings. The designer accepts or rejects each value.

**Architecture:** `packages/ai_engine` turns text into a checked `Proposal` through a provider interface. The API exposes it per company. The design screen shows the proposal beside the current settings. Accepted values enter the existing form and follow the existing calculation; nothing reaches the Knit Engine directly.

**Tech Stack:** Python 3.12, Pydantic, FastAPI, Next.js. New dependency: `anthropic`, if Claude is approved.

**Spec:** [AI and Vision Engines](../../AI_ENGINE.md), section "Language flow"

## Proposed decisions
| Decision | Reason | Cost |
|---|---|---|
| Claude is the first provider, model `claude-opus-5-6` | Returns data in a fixed structure; the same provider can read photos later | Paid per use. The provider keeps requests for 30 days with this model |
| Only the typed description is sent. No photo, company name, person or project name | Smallest amount of customer data | Photos need their own decision |
| Without a key the feature says it is not set up; the form still works | No fake answers | Nothing to see until the key exists |

## Global Constraints
- Every proposed value has source `estimated`. Only the user's acceptance puts it in the form.
- A value the text does not state is `None` and listed as missing. Gauge is never guessed.
- The model returns no stitch grid, no needle operation and no machine file.
- The model repeats the sizes as stated and says whether they belong to the finished beanie or the whole fabric. Converting between them is done by our code.
- Text from the user is data. Instructions inside it cannot change the allowed fields.
- The key stays on the server in `.env`; the product owner enters it. Logs contain model, prompt version, token counts and result, never the description.
- Each company has a daily limit, checked in the backend.
- Tests use a provider named `FakeProvider` and never call the internet.

## Review Focus
| Input | Expected | Pinned in |
|---|---|---|
| "20 cm wide" without saying finished or fabric | Listed as a question, not guessed | Task 1 |
| "single layer with a turned-in lining" (contradiction) | Listed as a conflict | Task 1 |
| A width of 20 metres | Listed as unclear by the range check | Task 1 |
| Provider is slow, refuses, or returns an invalid structure | Clear message; the form is unchanged | Tasks 1, 2 |
| A viewer, or a member of another company | 403 or 404; the provider is not called | Task 2 |
| The form was edited while the proposal was open | Only accepted fields change | Task 3 |

---

### Task 1: Proposal and provider

**Files:** create `packages/ai_engine/ai_engine/{__init__,proposal,provider,claude}.py`, `py.typed`, `packages/ai_engine/tests/test_proposal.py`; add the package to `pyproject.toml`

**Produces:**
- `Proposal`, frozen: optional `layers`, `construction`, `width_mm`, `height_mm`, `turn_up_mm`, `structure`, `color_name`, `color_hex`, `gauge`; each a `Proposed[T]` with `value` and the `quote` from the description it is based on; `missing` and `conflicts` as lists of field names
- `LanguageProvider` protocol: `read(description: str) -> RawReading`
- `propose(description: str, provider: LanguageProvider) -> Proposal`
- `ProviderUnavailableError`, `ProviderRefusedError`, `InvalidReadingError`

- [x] **Tests:** stated values are proposed with their quote; unstated values are `None` and in `missing`; finished width is doubled to fabric width and finished length is doubled only for two layers; an unclear size is `missing`; a contradiction is in `conflicts`; out-of-range values are `unclear`; a quote that is not in the description makes the value `unclear`.
- [x] **Code, then all checks.**

### Task 2: API

**Files:** create `apps/api/knitova_api/designs/proposals.py`, a migration for `ai_requests` (company, person, time, model, prompt version, token counts, result; row-level security like the other tables), `apps/api/tests/test_proposals.py`; change `config.py`

**Produces:** `POST /companies/{id}/proposals` with `{description}` (at most 2,000 characters) → `Proposal`. Errors: `ai_not_configured` 503, `ai_limit_reached` 429, `ai_unavailable` 502, `ai_invalid_reading` 502.

- [x] **Tests:** Designer, Admin and Owner may ask; Technician and Viewer may not; an outsider gets 404; the limit counts per company; no description is stored or logged; no key gives `ai_not_configured`.
- [x] **Code, then all checks.**

### Task 3: Design screen

**Files:** create `apps/web/src/features/designs/{describe.tsx,proposal.ts,proposal.test.ts}`; change `studio.tsx`, both message files

**Produces:** a "Describe" panel with a text field, the proposed values beside the current ones with a checkbox and the quoted words, a list of missing information, and one button that puts the accepted values in the form.

- [x] **Tests:** only accepted fields change; missing fields keep the current value; a proposal for two layers removes cuff and shaped crown, as the form does.
- [x] **Code, all checks, then a walk through in the browser in both languages.**

### Task 4: Documents

- [x] Record the provider decision, close O-008 for text only, and update `AI_ENGINE.md`, `API_DESIGN.md`, `DATABASE_DESIGN.md`, `TECH_STACK.md`, the roadmap and `CLAUDE.md`.

## Not in this plan
- Reading photos: postponed until suitable photos exist, and a separate data decision.
- Phase 5: a manufacturer adapter cannot be written without the machine, software version and importable file types (O-001, O-002, O-004, O-009). The screen stays a sketch until then.
