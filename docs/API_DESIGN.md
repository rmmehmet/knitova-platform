# API design

FastAPI generates the OpenAPI reference.

## Available today
Local only. It accepts requests addressed to `localhost` or `127.0.0.1`, and changes only from the web interface's own address. Paths start with `/api/v1`.

| Endpoint | Result |
|---|---|
| `GET /health` | The service is running |
| `POST /auth/register`, `/auth/confirm` | Create an account and confirm the address |
| `POST /auth/login`, `/auth/logout` | Start and end a session |
| `POST /auth/forgot`, `/auth/reset` | Send a link and set a new password, which ends every session |
| `GET /me`, `PATCH /me` | The signed-in person, and whether this is a platform admin; change the name |
| `GET /platform/companies`, `/people`, `/activity?before=`, `/logins?before=` | The admin panel, for reading only. Other people get 404. No designs, photos or notes, and no names of them (D-021) |
| `GET /companies`, `POST /companies` | Own companies with role; create one and become its owner |
| `PATCH /companies/{id}` | Change name and country |
| `GET /companies/{id}/members` | The team |
| `PATCH`, `DELETE /companies/{id}/members/{user_id}` | Change a role; remove a member |
| `GET`, `POST /companies/{id}/invitations`, `DELETE …/{invitation_id}` | Open invitations; invite an address; cancel. The secret of the link is returned once |
| `POST /invitations/accept` | Join with the link, signed in with the invited address |
| `GET`, `POST /companies/{id}/machines`, `PATCH`, `DELETE …/{machine_id}` | The machines as the company describes them, with optional `needles` and `yarn_carriers`; not verified. A design keeps a copy in `limits.machine` |
| `GET /companies/{id}/activity?before=` | Who did what, newest first, 50 at a time; `next` starts the following page. Changes to people and roles only for Owner and Admin (D-015) |
| `GET`, `POST /companies/{id}/projects`, `PATCH`, `DELETE …/{project_id}` | Projects; deleting one deletes its designs |
| `GET`, `POST /companies/{id}/designs`, `GET`, `DELETE …/{design_id}` | Designs with their newest version |
| `PATCH /companies/{id}/designs/{design_id}` | Send to review, approve or return, with a `note`. A return without one is refused. The design lists its `reviews`, newest first (D-020) |
| `GET`, `POST …/{design_id}/photos` | Reference photos; the file is the whole request body, `?view=` says what it shows. PNG or JPEG, 20 MB, 12 for each design |
| `GET`, `PATCH`, `DELETE …/photos/{photo_id}` | The picture (`?size=small` for a small one); correct its view; remove it |
| `POST …/photos/{photo_id}/beanie`, `/motif` | Read a marked rectangle, for people who edit designs: sizes, colour and density of a beanie whose `width_mm` is given, or the motif as a PNG. Estimates; nothing is saved (D-024) |
| `POST …/{design_id}/versions`, `GET …/versions/{number}` | Save a version; read an earlier one |
| `GET …/versions/{number}/package` | The handoff package of a saved version as a ZIP file |
| `GET …/versions/{number}/machine-trial` | Untested `.000` and `.DOT` files with a warning, as a ZIP file. Needs `gauge`, `carrier`, `speed` and `stitch_length` (D-027, D-028) |
| `POST /companies/{id}/designs/preview` | Calculate without saving |
| `GET`, `POST /companies/{id}/proposals` | Which `provider` reads descriptions (`local`, `claude` or null); read one `description` into proposed settings, for people who edit designs. Nothing is saved in a design. 50 in 24 hours for each company (D-022, D-023) |

Errors have a stable `code`, and 422 also names the `fields`. Design settings that cannot be calculated return 422 with `messages`.

Login allows 10 attempts and e-mail requests allow 5 per address in 15 minutes. An invitation lasts seven days and works once. A session lasts 14 days, a confirmation link two days, a password link one hour. There is no limit per sender yet; it is needed before the API is reachable from a network.

The rest of this document is the draft for what follows.

## Conventions
- Base path `/api/v1`; JSON; UTC timestamps; names include units.
- Tenant resources sit under `/companies/{company_id}`.
- Lists use cursor pagination. Today only the activity does; the other lists are returned whole.
- Errors have a stable `code`. A request ID follows.
- Another company's resource returns 404, so its existence is not revealed. A member without the required role gets 403.
- Slow work returns 202 with a job. Creating jobs and exports accepts an idempotency key.
- Saving a design version names its parent version; an outdated parent returns 409.

## Resources
| Area | Examples (tenant paths shortened) |
|---|---|
| Processing | `POST /designs/{id}/analyze`, `GET /jobs/{id}` |
| Validation | `POST /versions/{id}/validate` |
| Machines | `GET /machine-profiles` |
| Exports | `POST /versions/{id}/exports`, `GET /exports/{id}` |
| Health | `GET /health/live`, `GET /health/ready` |

## Security
- Login is our own (D-013): Argon2id password hashes, sessions that can be ended on the server, and an HTTP-only, SameSite cookie. Changes sent by another site are refused.
- Rate limits on login, upload, AI and export.
- Uploads: allowed types only, real content checked, size and pixel limits. Only a newly encoded copy is stored, without location and camera data.
- Changes to companies, people, projects, designs, photos and machines are recorded. Package downloads are recorded in the activity of the company. Logins are recorded for platform admins, without the address when it has no account.
