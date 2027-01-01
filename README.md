# KNITOVA

**Intelligent Knitting Platform**

KNITOVA turns product photographs and a written description into a validated, editable knitting design. The first product is the knitted beanie; the first target machine is a SHIMA SEIKI model to be confirmed.

**Status: early development. The tool writes files for a knitting technician; nothing here produces a machine program.**

```bash
python knitova.py fixtures/example/plain.toml
```

The package is written to `output/plain`. Open `preview.html` to see it.

The web interface needs two terminals. See [the web application](apps/web/README.md) for the first installation.

```bash
python start_api.py
```

```bash
npx pnpm@12.31.0 --dir apps/web dev
```

Then open `http://localhost:3000`. Accounts and companies are stored in a local database; [PostgreSQL](https://www.postgresql.org) must be installed. Projects and saved designs are kept only in the browser.

- [Vision](docs/PROJECT_VISION.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap](docs/DEVELOPMENT_ROADMAP.md)
- [Decision log](docs/DECISION_LOG.md)
- [Phase 1 design](docs/superpowers/specs/2026-12-26-phase-1-knit-core-design.md)
