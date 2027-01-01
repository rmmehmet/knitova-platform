# Database design

`users`, `platform_admins`, `logins`, `sessions`, `email_tokens`, `attempts`, `companies`, `memberships`, `invitations`, `projects`, `designs`, `design_versions`, `reviews`, `assets`, `machines`, `ai_requests` and `audit_logs` exist; see `apps/api/migrations`. The other tables are still a concept.

## Main tables
| Table | Purpose |
|---|---|
| `users` | Person and login identity; global, not tenant-owned |
| `sessions`, `email_tokens` | Logins and e-mail links; only hashes of their secrets |
| `platform_admins` | Who may open the admin panel. The application can only read it; `platform_admin.py` changes it |
| `logins` | Successful and refused logins. The application can only add to it. How long they are kept is part of O-010 |
| `attempts` | Recent login and e-mail requests, for the limits |
| `companies` | Tenant and settings |
| `memberships` | User, company and role; unique per user and company |
| `invitations` | Expiring, single-use; token stored hashed |
| `projects` | Work container |
| `assets` | Reference photos of a design: view, size and hash. The files are outside the database (D-016) |
| `designs` | Design within a project |
| `design_versions` | Immutable settings with any motif corrections and yarn details, motif image (D-014) and author. The pattern is calculated from them; storing the Design IR follows with the editor |
| `reviews` | Review steps of a design: version, new status, note and author. Never changed (D-020) |
| `ai_requests` | Requests to the language model: person, time, model, prompt version, token counts and result. Never the description (D-022) |
| `machine_profiles` | Verified global specifications with sources |
| `machines` | A company's own machine, as its people describe it, with needles and yarn carriers when known; not verified |
| `jobs` | Background work and status |
| `exports` | Files made from one design version, with validation level |
| `production_runs` | Samples and production results |
| `audit_logs` | Who did what, written with the change itself. The application can add and read entries, never change or delete them |

All tables except `users`, `platform_admins`, `logins`, `sessions`, `email_tokens`, `attempts`, `companies` and `machine_profiles` carry `company_id`. A company row is visible only to its members.

## Tenant isolation
1. The API resolves the company from the URL and verifies active membership.
2. Repositories cannot run without a company context.
3. Foreign keys between tenant tables include `company_id`, so records cannot point across companies.
4. Row-level security is enabled and forced. The application role neither owns the tables nor can bypass it.
5. Company context is set per transaction, so pooled connections cannot leak it.
6. Workers receive the company ID and apply the same context.
7. Files are private. The API reads each one after the membership check; short-lived links may replace this with the server storage.

Platform admins do not see company designs. The admin panel reads through four database functions (`platform_…`) that check the admin again and return only names, addresses, roles, times and counts. They run as the owner of the tables, which has a policy of its own for reading; the application role gets no wider access (D-021). Support access would need a separate, audited process.

## Roles
| Action | Owner | Admin | Designer | Technician | Viewer |
|---|---|---|---|---|---|
| Transfer or delete company | ✓ | | | | |
| Manage members and settings | ✓ | ✓ | | | |
| Manage machines | ✓ | ✓ | | | |
| Create and edit designs | ✓ | ✓ | ✓ | | |
| Review and approve designs | ✓ | ✓ | | ✓ | |
| Export | ✓ | ✓ | ✓ | ✓ | |
| Record production result | ✓ | ✓ | ✓ | ✓ | |
| View | ✓ | ✓ | ✓ | ✓ | ✓ |
| See changes to people and roles | ✓ | ✓ | | | |

An Admin cannot change or remove an Owner. Each company always has at least one Owner.

## Conventions
UUID keys (`audit_logs` counts upwards, to keep the order), UTC timestamps, migrations through Alembic, and IR stored as versioned JSON. Photos are kept in a private folder for now and in object storage before publication (D-016). Retention and deletion rules are part of O-010.

## Required tests
For every tenant resource: another company's read, list, update, delete, file access and job access must fail. Row-level security is also tested directly, without the API.
