# API

FastAPI backend. Calls the packages; contains no textile logic.

**Status:** local only. It calculates a design preview and builds the handoff package. It stores nothing and has no login, so it must not be reachable from a network. Accounts, companies and storage come later; see [the roadmap](../../docs/DEVELOPMENT_ROADMAP.md).

Start it from the repository root:

```bash
python start_api.py
```

It answers on `http://127.0.0.1:8000`. The reference is at `/docs`.
