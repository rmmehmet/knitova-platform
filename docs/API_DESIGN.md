# API design

FastAPI generates the OpenAPI reference.

## Available today
Local only. It accepts requests addressed to `localhost` or `127.0.0.1`, and changes only from the web interface's own address. Paths start with `/api/v1`.

| Endpoint | Result |
|---|---|
| `GET /health` | The service is running |
| `POST /designs/preview`, `POST /designs/package` | Calculated design, or the handoff package as a ZIP file. No login needed yet; nothing is stored |
| `POST /auth/register`, `/auth/confirm` | Create an account and confirm the address |
| `POST /auth/login`, `/auth/logout` | Start and end a session |
| `POST /auth/forgot`, `/auth/reset` | Send a link and set a new password, which ends every session |
| `GET /me`, `PATCH /me` | The signed-in person; change the name |
| `GET /companies`, `POST /companies` | Own companies with role; create one and become its owner |
| `PATCH /companies/{id}` | Change name and country |
| `GET /companies/{id}/members` | The team |
| `PATCH`, `DELETE /companies/{id}/members/{user_id}` | Change a role; remove a member |

Errors have a stable `code`, and 422 also names the `fields`. Design settings that cannot be calculated return 422 with `messages`.

Login allows 10 attempts and e-mail requests allow 5 per address in 15 minutes. A session lasts 14 days, a confirmation link two days, a password link one hour. There is no limit per sender yet; it is needed before the API is reachable from a network.

The rest of this document is the draft for what follows.

## Conventions
- Base path `/api/v1`; JSON; UTC timestamps; names include units.
- Tenant resources sit under `/companies/{company_id}`.
- Lists use cursor pagination.
- Errors have a stable `code`. A request ID follows.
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
- Login is our own (D-013): Argon2id password hashes, sessions that can be ended on the server, and an HTTP-only, SameSite cookie. Changes sent by another site are refused.
- Rate limits on login, upload, AI and export.
- Uploads: allowed types only, real content checked, size and pixel limits, re-encoded before processing.
- Audit login events, membership and role changes, exports and deletions.
