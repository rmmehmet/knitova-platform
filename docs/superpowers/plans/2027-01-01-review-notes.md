# Review Notes: Implementation Plan

**Status:** completed on 2027-01-01 with option A. Added: steps without a note are kept too, so that the list is complete and an old reason is never shown as the current one.

**Goal:** A technician who returns a design says what must change, and the designer reads it in the design. Today "Return to draft" carries no reason.

**Spec:** [Roadmap](../../DEVELOPMENT_ROADMAP.md) Phase 2, [permissions](../../DATABASE_DESIGN.md).

**Not in this plan:** e-mail notices, files in notes, mentions, and marks on the drawing.

## Decision: who writes notes
| Option | For | Against |
|---|---|---|
| **A. A note with each return, and an optional one with sending and approving (recommended)** | Clear and short; every note belongs to a step and a version | No free conversation between the steps |
| B. Free conversation in each design | Questions can be asked at any time | Needs unread marks, editing and deleting to be useful. It can be added later on top of A |

## Constraints
- Returning needs a reason. Sending and approving may have a note.
- A note keeps its author, time and version number, and is never changed afterwards.
- Everyone who may open the design reads its notes. Only people who may take the step write one.
- Notes are deleted with the design. The activity log records the step as now, without the text of the note.
- Each query is limited to the company in the backend.

## Tasks
Each task: tests first, then code, then all checks.

1. **Table and API.** Notes with the status change. Proves: returning without a reason is refused; another company cannot read notes.
2. **Design screen.** Ask for the note when returning, sending or approving; show the notes next to the design, newest first, and the last reason at the top while the design is a returned draft.
3. **Finish.** Walk through with two people in both languages. Update the documents.

## Done when
A technician returns a design with a reason, the designer reads it, corrects the design and sends it again with a note, and both notes stay with their versions.
