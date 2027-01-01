# Admin Panel and Closing of Phases 2 and 3: Implementation Plan

**Status:** completed on 2027-01-01, without suspending companies. The former audit page became the logins page; changes to companies and people are in the system activity.

**Goal:** The admin panel shows the real companies and people instead of invented examples. After this, what remains of Phases 2 and 3 depends on outside answers only.

**Spec:** [Roadmap](../../DEVELOPMENT_ROADMAP.md) Phase 3, [database design](../../DATABASE_DESIGN.md), D-011.

**Not in this plan:** payments, plan limits, support access to designs, and public hosting.

## Decision
The panel only shows. Companies are not suspended (product owner, 2027-01-01); this can be added later.

## Constraints
- A platform admin is not a company role. Only a command on the server makes or removes one; no page or API can.
- The backend checks each admin request. Other people get 404, as if the panel did not exist.
- The panel shows names, addresses, roles, dates and counts. It never shows designs, motifs, photos or review notes, not even in the activity: names of designs and projects are left out.
- Reading across companies goes through narrow database functions that return only these values. The row-level security of the company tables stays as it is.

## Tasks
Each task: tests first, then code, then all checks.

1. **Admin access.** The server command, the check, and the database functions. Proves: an Owner who is no platform admin gets 404 everywhere; no function returns design content.
2. **Admin API.** Companies, people, usage and activity, for reading only.
3. **Admin pages.** Real data on every page. Subscriptions is shown as planned, without buttons. The invented examples are removed from the web interface.
4. **Record downloads and logins.** Package downloads appear in the activity of the company. Logins are recorded for the platform admin.
5. **Finish.** Walk through with an admin, an owner and an outsider in both languages. Update the documents.

## What then remains, and why
| Item | Waits for |
|---|---|
| Sending real e-mails | Choice of a provider (O-013) |
| Verified machine profiles | Machine details from the factory (O-001) |
| User-marked photo regions | Photo analysis; proposed to move to Phase 4, because marking alone would do nothing |
| A designer corrects a real pattern without outside tools | One real pattern to try |

## Done when
A platform admin sees the real companies and people, nobody else can, and no invented data is left in the interface.
