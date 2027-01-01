# Architecture

## Overview
```
Web (Next.js)
   │ HTTPS
FastAPI modular monolith ── PostgreSQL
   │            └────────── S3-compatible storage
   └─ Redis / Celery workers
         │
Photos + text → Vision / AI → Design Spec → Knit Engine → Design IR → Validator → Handoff export
               (proposes)    (user confirms)                                │
                                                          later: Machine IR → Adapter → machine file
```

One deployable backend with strict internal boundaries. Workers use the same code for slow jobs. Splitting out services stays possible, but needs evidence such as separate scaling requirements.

## Modules
| Module | Owns | Must not |
|---|---|---|
| Vision Engine | Image preparation, regions, colours, motifs | Present estimates as measurements |
| AI Engine | Language to proposed Design Spec, clarification questions | Produce stitches or machine commands |
| Knit Engine | Stitch calculations, Design IR, textile validation | Import web, database, AI or manufacturer code |
| Machine Engine | Profiles, constraints, adapters, file validation | Guess undocumented formats |
| Handoff | Grid images, technical sheet, preview | Change the pattern or hide a check that did not run |
| Pipeline | Settings to package, command-line tool | Contain textile rules of its own |
| API | Accounts, tenancy, authorization, projects, files, jobs | Contain textile logic |
| Design Studio | Editing, preview, versions | Be the only place a rule is enforced |

Dependencies point inwards: API → engines; Machine Engine → Knit Engine's IR types. The Knit Engine depends on no other module.

## Three representations
1. **Design Spec:** what the user wants. Size, colours, construction, gauge, each with its source.
2. **Design IR:** which stitch goes where. A grid of colours and structures in named sections. Independent of any machine.
3. **Machine IR:** how it is knitted. Needles, beds, carriers, transfers and operation order. Not designed until the target machine is known.

Levels 2 and 3 are separate because one colour grid can be knitted in several ways. Backing structure, carrier movement and shaping are decisions the grid does not contain.

## Trust boundaries
- Uploaded files are untrusted: check real type, size and dimensions; re-encode images before use.
- User text and text inside images may contain instructions. The AI Engine treats both as data and returns only schema-valid values.
- Rules are enforced in the backend; the interface repeats them only for convenience.

## Multi-tenancy
Every tenant-owned row carries `company_id`. The API checks membership and role, repositories require a company context, and PostgreSQL row-level security is a second barrier. See [DATABASE_DESIGN.md](DATABASE_DESIGN.md).

## Environments
Development, staging and production are separate and configured by environment variables. No public deployment without the product owner's explicit approval. Before production: health checks, structured logs, monitoring, and backups with a tested restore.

## Simulation (later)
2D and 3D previews will read the Design IR and never modify it. This keeps simulation replaceable.
