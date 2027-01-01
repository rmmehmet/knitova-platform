# Infrastructure

**Development database:** `dev_database.py` uses the PostgreSQL programs installed on the computer to run a separate server for this project. Its data is in `.postgres/` and it listens on `127.0.0.1:5433`. Another PostgreSQL server on the computer is not touched. `start_api.py` starts it; to start it alone:

```bash
python infra/dev_database.py
```

It keeps running until the computer is shut down. To stop it earlier (adjust the version):

```bash
"/c/Program Files/PostgreSQL/18/bin/pg_ctl" stop -D .postgres/data
```

To begin again with an empty database, stop it, then delete `.postgres/`, `.storage/` and `.env`. All local accounts and photos are lost.

There is no automatic backup. A copy needs both `.postgres/` (with the server stopped) and `.storage/`, because photos are not in the database.

**Not started:** Docker, CI/CD and deployment. See [the roadmap](../docs/DEVELOPMENT_ROADMAP.md).
