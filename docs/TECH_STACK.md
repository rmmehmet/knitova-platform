# Technology stack

Exact versions are pinned when each component is first created.

| Area | Choice | First needed |
|---|---|---|
| Core engine | Python, Pydantic, NumPy | Phase 1 |
| Image processing | OpenCV; Pillow for opening files | Phase 1 |
| Product segmentation | Small pretrained model run locally; not chosen, licence must allow commercial use | Phase 1 |
| Technical sheet | ReportLab with the DejaVu Sans font | Phase 1 |
| Web | Next.js, React, TypeScript, Tailwind CSS, Radix UI, next-intl, TanStack Query, React Hook Form, Zod | In use |
| Pattern canvas | The browser's own canvas (D-018); Konva.js if movable objects are needed | In use |
| API | FastAPI, SQLAlchemy, Alembic, argon2-cffi | In use, local only |
| Data | PostgreSQL | In use, local only |
| Files | Private folder `.storage/` during development (D-016); S3-compatible storage | Folder in use; S3 before publication |
| Jobs | Redis and Celery | Phase 3 |
| Language model | `llama3.1:8b` through Ollama (D-023), or Claude through the `anthropic` package (D-022), behind one interface | Phase 4 |
| Vision model | Not chosen | Phase 4 |
| Mobile | React Native, Expo | Phase 6 |
| Delivery | Docker, GitHub Actions | Checks from Phase 1; deployment later |

## Notes
- **Python:** 3.12, in a project `.venv`.
- **Package managers:** uv (Python, installed) and pnpm (JavaScript, run through `npx pnpm@12.31.0`). `uv.lock` and `pnpm-lock.yaml` pin exact versions.
- **Canvas:** one shape per stitch may be slow on large grids. Test a single bitmap layer with interactive overlays first.
- **Hosted models:** the development PC has 16 GB RAM, a laptop GPU and about 33 GB free disk, so only small models run here: an 8B model needs 10 to 20 seconds for a description and most of the free memory. Sending customer photos to a provider needs a data-handling review and customer consent.
- **Licences:** check every dependency's licence for commercial SaaS use before adding it.
