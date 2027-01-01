# Shared Activity Log and Company Machines: Implementation Plan

**Status:** completed on 2027-01-01 with option A.

**Goal:** Everyone in a company sees the same activity and the same machine list. After this, no company page depends on data in one browser.

**Spec:** [DATABASE_DESIGN.md](../../DATABASE_DESIGN.md), [API_DESIGN.md](../../API_DESIGN.md), D-011.

**Not in this plan:** photo upload, machine profiles with verified values, machine files, and the platform admin panel. They stay Demo or Planned.

## Decision: who sees the activity
| Option | For | Against |
|---|---|---|
| **A. Every member sees design work; changes to people and roles only Owner and Admin (recommended)** | Colleagues can follow the work; access changes stay with those responsible | Two kinds of entries to keep apart |
| B. Every member sees everything | Simplest | A viewer sees who was invited, promoted or removed |

## Constraints
- An entry is written in the same database transaction as the change, so neither exists without the other.
- Entries can be added and read, never changed or deleted by the application. They name the person, the action, the target and the time; no passwords, links or design content.
- Both tables carry `company_id` with row-level security forced.
- Machine data is what the company typed. It is labelled "not verified" and is not used in any calculation (rule 1).
- Machines and activity already in a browser are not moved automatically.

## Tasks
Each task: tests first, then code, then all checks.

1. **Activity log.** `audit_logs` table; every existing change to a company, member, invitation, project or design writes one entry; a list in pages, newest first. Proves: a refused change leaves no entry; entries cannot be changed; another company gets 404; each role sees only its kinds.
2. **Machines.** `machines` table; list, add, change, remove. Proves: every role against every action; 404 across companies.
3. **Web interface.** Connect the activity page, dashboard, notifications and machines page. Remove their demo data and the yellow notice from the company pages.
4. **Finish.** Walk through with two people in both languages. Update the documents.

## Done when
One person adds a machine and approves a design, and a colleague in another browser sees both, with the right name and time.
