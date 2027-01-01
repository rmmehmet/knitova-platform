# Development roadmap

Each phase starts only after the product owner approves it. No dates are given because the machine details and technician availability are unknown.

| Phase | Result | Done when |
|---|---|---|
| **0. Foundation** | Repository and documents | Documents approved |
| **1. Prove the core** | Photo → stitch grid, for plain beanies first, then with automatic motif extraction → validation → handoff package | A technician confirms the package is a usable starting point |
| **2. Pattern editor** (interface started early, D-009) | Information architecture and design system for approval, then the web editor: colours, resize, zoom, undo, and user-marked photo regions analysed separately | A designer corrects a real pattern without outside tools |
| **3. Accounts and companies** | Login, roles, projects, uploads, versions, audit log | Tests prove one company cannot reach another's data |
| **4. AI assistance** | Multi-photo analysis and natural-language Design Spec | Measured improvement over manual entry on an agreed test set |
| **5. Machine output** | Machine IR and first adapter | Files load in the target software and a sample is knitted and recorded |
| **6. Mobile** | Android and iOS app on the same API | Approved for store release |
| **7. Expansion** | More products, machines and simulation | Defined later |

The web interface already shows the screens of Phases 2 and 3. The design screen calculates with the Knit Engine. Accounts, companies, roles, invitations, projects, saved designs, motif corrections, yarn details, review notes, reference photos, machines with a check of needles and yarn carriers, activity and the admin panel are real; no invented examples are left.

Open in Phases 2 and 3, each waiting for an answer from outside: sending e-mails (O-013), verified machine profiles (O-001), and a designer correcting one real pattern. User-marked photo regions came with the photo analysis, because marking alone would do nothing.

Phase 4 has started: a typed description becomes proposed settings, read by a free local model (D-023) or Claude (D-022). It was measured with invented descriptions only. A marked beanie or motif on a photo is read too (D-024), without measured accuracy. Analysing several photos together has not started.

Pilot use by a second company requires Phase 3. Machine-format research for Phase 5 can run alongside earlier phases.

## MVP features by phase
| Brief feature | Phase |
|---|---|
| Stitch matrix, technical validation, export | 1 |
| Beanie configuration | 1 (file), 2 (interface) |
| Vision-based extraction | 1 (automatic, one photo), 2 (user-marked regions), 4 (several photos) |
| Interactive editor | 2 |
| Authentication, companies, projects, multi-angle upload | 3 |
| Machine selection | 3 (verified profiles only) |
| Natural-language description | 4 |
| Machine adapter architecture | Boundary defined in 0; built in 5 |
