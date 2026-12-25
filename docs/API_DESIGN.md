# API design

Draft for Phase 3. No API exists yet. FastAPI will generate the OpenAPI reference.

## Conventions
- Base path `/api/v1`; JSON; UTC timestamps; names include units.
- Tenant resources sit under `/companies/{company_id}`.
- Lists use cursor pagination.
- Errors use the standard problem-details format with a stable `code` and request ID.
- Another company's resource returns 404, so its existence is not revealed. A member without the required role gets 403.
- Slow work returns 202 with a job. Creating jobs and exports accepts an idempotency key.
- Saving a design version names its parent version; an outdated parent returns 409.

## Resources
| Area | Examples (tenant paths shortened) |
|---|---|
| Session | `POST /auth/login`, `POST /auth/logout`, `GET /me` |
| Companies | `POST /companies`, `/members`, `/invitations` |
| Projects | `/projects`, `/projects/{id}` |
| Files | `POST /assets` for an upload link, then `POST /assets/{id}/complete` to verify |
| Designs | `/projects/{id}/designs`, `/designs/{id}/versions` |
| Processing | `POST /designs/{id}/analyze`, `GET /jobs/{id}` |
| Validation | `POST /versions/{id}/validate` |
| Machines | `/machines`, `GET /machine-profiles` |
| Exports | `POST /versions/{id}/exports`, `GET /exports/{id}` |
| Health | `GET /health/live`, `GET /health/ready` |

## Security
- Authentication method is open (O-007). If built in-house: Argon2id password hashing, revocable sessions, and secure HTTP-only cookies with CSRF protection for the web.
- Rate limits on login, upload, AI and export.
- Uploads: allowed types only, real content checked, size and pixel limits, re-encoded before processing.
- Audit login events, membership and role changes, exports and deletions.
