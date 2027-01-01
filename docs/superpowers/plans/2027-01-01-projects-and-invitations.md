# Stored Projects, Designs and Invitations: Implementation Plan

**Status:** completed on 2027-01-01 with option A.

**Goal:** A company's projects and designs are stored by the API instead of one browser, and an owner can bring colleagues in. Two people of one company see and continue the same design.

**Spec:** [DATABASE_DESIGN.md](../../DATABASE_DESIGN.md), [API_DESIGN.md](../../API_DESIGN.md), D-011, D-013.

**Not in this plan:** photo upload, machines, audit log and platform admin. They stay labelled Demo or Planned.

## Decision: where motif images are kept
| Option | For | Against |
|---|---|---|
| **A. In the database, next to the version (recommended)** | Nothing new to run; the same row-level security protects the image | Not suitable for many large photos |
| B. Separate file storage now | Needed later for photos anyway | Another service to run and protect before there is a need |

With A, photos still go to file storage when photo upload is built.

## Constraints
- Every new table carries `company_id`, has row-level security forced, and its foreign keys include `company_id`.
- A saved version never changes. Saving names the version it started from; if someone else saved meanwhile, the API returns 409 and nothing is overwritten.
- The API checks settings and motif with the existing engine rules before storing them.
- Permissions come from the one table in the API: editing, reviewing and exporting follow D-011.
- Invitations work without e-mail: the owner copies a link that works once, for one address, for seven days. Only its hash is stored.
- Designs already in a browser are not moved automatically.

## Tasks
Each task: tests first, then code, then all checks.

### 1. Invitations
`invitations` table; create, list, cancel, accept. An admin cannot invite an owner.

Proves: a link works once, expires, and only for the invited address; cancelling ends it; another company gets 404.

### 2. Projects and designs
`projects`, `designs`, `design_versions` tables; create, list, read, change, delete, save a version, change the status.

Proves: 404 across companies for every endpoint; every role against every action; two people saving at once lose nothing.

### 3. Calculation behind the login
Preview and package need a signed-in member. The package is built from a saved version.

Proves: signed-out requests get 401; a viewer cannot download a package.

### 4. Web interface
Connect invitations, projects, the design screen and the version list. Remove their demo data and labels. Show a clear choice when someone else saved first.

### 5. Finish
Walk through with two people in both languages. Update the documents.

## Done when
An invited colleague opens the same design in another browser, saves a new version, and the first person sees it.
