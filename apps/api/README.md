# API

FastAPI backend. Calls the packages; contains no textile logic.

**Status:** local only. It handles accounts, companies and roles, calculates a design preview and builds the handoff package. Designs are not stored yet and calculating one needs no login, so it must not be reachable from a network. See [the roadmap](../../docs/DEVELOPMENT_ROADMAP.md).

Start it from the repository root:

```bash
python start_api.py
```

It answers on `http://127.0.0.1:8000`. The reference is at `/docs`.

The first start creates a [development database](../../infra/README.md) and the `.env` file with random passwords. Every start brings the database structure up to date.

No e-mail is sent. Messages with their links are written to `output/mail`.

| Folder | Content |
|---|---|
| `knitova_api/accounts` | Registration, login, sessions, passwords |
| `knitova_api/companies` | Companies, members, and the one table of permissions |
| `migrations` | Changes to the database structure |

The tests use a second database, `knitova_test`, and empty it each time. Start the API once before running them, or run `python infra/dev_database.py`.
