# Real Accounts and Companies: Implementation Plan

**Status:** done on 2027-01-01 with option A (D-013). One difference: the database does not run in Docker, which failed to start on the PC, but as a separate local PostgreSQL server (`infra/dev_database.py`, O-012).

**Goal:** Replace the demo login and demo companies with real ones. A person registers, confirms the e-mail address, creates a company and returns later from another browser. One company can never reach another.

**Spec:** [DATABASE_DESIGN.md](../../DATABASE_DESIGN.md), [API_DESIGN.md](../../API_DESIGN.md), D-011.

**Not in this plan:** projects and designs in the database, invitations, audit log and platform admin. They follow in two later plans and stay labelled Demo until then.

## Decision O-007: who handles login
| Option | For | Against |
|---|---|---|
| **A. Inside our API (recommended)** | No monthly cost, personal data stays with us, works offline during development | We maintain the security code and must send e-mails ourselves |
| B. Managed provider | Ready screens, two-step login included | Cost grows with users, personal data goes to another company, harder to leave |

A is recommended because the rules for companies and roles must live in our API either way. Established libraries do the sensitive parts; nothing cryptographic is written by hand.

## Constraints
- PostgreSQL runs in Docker, reachable only from this computer. Passwords come from `.env`, which is never committed; `.env.example` shows the names.
- Passwords are stored only as Argon2id hashes. Session and e-mail tokens are random and stored only as hashes.
- The browser gets the session in an HTTP-only, SameSite cookie. No token is visible to page scripts.
- Login, registration and password reset answer the same way whether or not an address exists, and are rate limited.
- Another company's address returns 404. A member without the needed role gets 403.
- Row-level security is on, and the application's database user cannot bypass it.
- No real e-mail is sent. During development messages are written to a local folder. The e-mail provider is a later decision.
- The API still listens only on this computer.

## Tasks
Each task: tests first, then code, then all checks. Isolation tests run against real PostgreSQL, not a stand-in.

### 1. Database
`infra/compose.yaml`, `.env.example`, `apps/api/knitova_api/{config,database}.py`, Alembic migrations for `users`, `sessions`, `email_tokens`, `companies`, `memberships`.

Proves: migrations run on an empty database and back; the application user cannot read a membership without a company or user context.

### 2. Accounts
`apps/api/knitova_api/accounts/`: register, confirm e-mail, login, logout, forgotten password, new password, `GET /me`.

Proves: a wrong password and an unknown address give the same answer; tokens expire and work once; a new password ends all other sessions; an unconfirmed address cannot log in; repeated attempts are slowed down.

### 3. Companies and roles
`apps/api/knitova_api/companies/`: create, list own, read, change details, list members, change role, remove member. One permission table in the API, equal to `apps/web/src/demo/permissions.ts`.

Proves: for every endpoint, a member of company A gets 404 for company B; every role is tested against every action; the last owner cannot be removed or changed, even by two requests at once.

### 4. Web interface
Connect the sign-in pages, company selection, company settings, team list and account page to the API. Remove their demo data and Demo labels. Parts that are still examples keep the label.

Proves: signed-out visitors reach the login page; expired sessions return there; forms show the API's messages in both languages.

### 5. Finish
Walk through registration to company in the browser, in both languages. Update the documents and O-007.

## Done when
Two people in two browsers each see only their own company, the isolation tests pass, and no password or token appears in logs, files under version control or page scripts.
