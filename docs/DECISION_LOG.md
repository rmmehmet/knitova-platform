# Decision log

**Approved** decisions come from the product owner. **Architecture baseline** entries were proposed by the architect and accepted with the Phase 0 documents on 2026-12-26. **Open** ones block the phase shown.

## Approved
| ID | Date | Decision | Reason and consequence |
|---|---|---|---|
| D-001 | 2026-12-26 | Target the exact SHIMA SEIKI machine the product owner has access to | Allows real validation. The first version is tied to one model. Model details are awaited. |
| D-002 | 2026-12-26 | First export is a technician handoff: stitch grid and technical sheet. Direct machine files come later | Useful sooner with less risk. A technician must finish the program. |
| D-003 | 2026-12-26 | Build the Knit Engine before login and company management | Tests the greatest product risk first. Multi-user features arrive later; tenant isolation is still designed now. |
| D-004 | 2026-12-26 | Postpone the mobile app until the core is proven | The responsive web app covers photo upload. No app store presence early on. |
| D-005 | 2026-12-26 | Phase 1 extracts the motif fully automatically. User-marked regions, analysed separately, follow in Phase 2 | Closest to the final vision. The architect recommended assisted extraction first, because automatic errors are harder to trace; saved intermediate results and separate stage tests reduce that risk. |
| D-006 | 2026-12-26 | Support beanies in general, both flat-knitted with a seam and seamless | The design model records the construction instead of assuming one. Which types can be produced still depends on the machine. |
| D-007 | 2027-01-01 | Start with plain, single-colour beanies; motif extraction follows | The available reference beanies are plain, so results can be compared with real products. Motif extraction (D-005) waits for photos of patterned beanies. |
| D-008 | 2027-01-01 | The reference plain beanie has two layers: the fabric is folded inwards at the middle and both ends meet at the crown | Confirmed by the product owner from the fabric and beanie measurements. Patterns always state their layers. |
| D-009 | 2027-01-01 | Build the whole web interface now. Parts without a backend use example data and are labelled Demo | The product can be seen and discussed early. Example accounts give no protection, so nothing may be published before Phase 3. |
| D-010 | 2027-01-01 | English is the default language, Turkish the second. The tagline is "Intelligent Knitting Platform" | No text is written directly in the code. |
| D-011 | 2027-01-01 | Company roles are Owner, Admin, Designer, Technician and Viewer. Platform admin is separate | "Operator" became "Technician". One person can have different roles in several companies. |
| D-012 | 2027-01-01 | Navy navigation, white and light grey surfaces, one restrained green accent. Light theme by default, dark as an option | Applied as shared colour tokens in the web application. |
| D-013 | 2027-01-01 | Login is part of our own API (closes O-007) | Personal data stays with us and there is no monthly cost. We maintain the security code; established libraries do the sensitive parts. |
| D-014 | 2027-01-01 | Motif images are stored in the database, next to the design version | Nothing new to run, and the same row-level security protects them. Product photos will go to file storage when photo upload is built. |
| D-015 | 2027-01-01 | Every member sees the activity on projects, designs and machines. Only Owner and Admin see changes to people and roles | Colleagues can follow the work, while access changes stay with those responsible. |
| D-016 | 2027-01-01 | During development, photo files are kept in a private folder on the computer instead of MinIO | Nothing new to install. Only `storage.py` knows the folder; S3-compatible storage replaces it before the system is published. |
| D-017 | 2027-01-01 | Corrections are made in one motif and appear in every repeat; while there are corrections, the image, width and number of colours are locked | A new fabric size keeps the corrections. One single repeat cannot be different. |
| D-018 | 2027-01-01 | The motif editor draws with the browser's own canvas instead of Konva.js | A motif of 200 by 200 stitches reacts in about 7 ms (development build), and no new dependency is needed. Konva.js stays an option if the editor needs movable objects. |
| D-019 | 2027-01-01 | Yarn names and codes are kept in each design, tied to the motif colour; a yarn list of the company comes later | Nobody must fill a list first and versions stay complete. The same yarn is typed again in the next design. |
| D-020 | 2027-01-01 | Each review step keeps a note with its version. A return needs a reason; sending and approving may have a note | Every note belongs to a step and is never changed. There is no free conversation; it can be added later. |
| D-021 | 2027-01-01 | The admin panel only shows companies, people, counts, activity and logins. Companies are not suspended. Only a command on the server makes a platform admin | The work of a company stays private, and no web request can give this access. Suspending can be added later. |
| D-022 | 2027-01-01 | Claude (`claude-opus-5-6`) reads typed descriptions, for now. It sits behind an interface, and a free model that runs by itself is looked at later. No key is entered until the product owner decides about paying | The feature is complete and sends nothing until then, so its quality with a real model is not measured yet. Only the description leaves our server; the provider keeps it for 30 days. Photos need their own decision. |
| D-023 | 2027-01-01 | A free model can read descriptions on our own computer through Ollama: `llama3.1:8b`, which was already installed. When both are set up, it is used instead of Claude | No cost per request, and the description does not leave the computer. It is slower and makes mistakes, so the user still accepts each value. Other models can be measured with `evaluate_ai.py`. |
| D-024 | 2027-01-02 | The user marks one beanie or one motif on a photo and says where the crown points. Ordinary image processing on our own computer reads it, without an AI model. Every value is shown as an estimate, and the knitting density is never chosen beforehand | Works in crowded photos, costs nothing and sends no photo away. It changes the order of D-005 and D-007: marking comes before automatic extraction, which is not built. Accuracy is not known: no photo has measured values beside it, and there is no photo of a patterned beanie. |
| D-025 | 2027-01-02 | The first machine file to aim for is the `.dat` file of KnitPaint. The product owner is the factory for now | The product owner's own program and machine can test it. The format is not published, so nothing is written before a real sample file is understood. |
| D-026 | 2027-01-02 | A design can name one of the company's machines. Its stitches and colours are then checked against the needles and yarn carriers the company entered. The design keeps a copy of these details. Before, `KNIT_ENGINE.md` allowed this check only with a verified machine profile | A design that cannot fit is found early. The numbers are labelled as entered by the company, a missing number is reported as not checked, and the other limits of the machine always are. Saved versions stay as they were when the list of machines changes. |
| D-027 | 2027-01-02 | At the product owner's request, trial `.000` and `.DOT` files are written from two sample files they state were saved in KnitPaint, before the form is verified and ahead of Phase 5. Only the command line offers them, and only when asked | The product owner can check a result in KnitPaint. This departs from D-025, which names `.dat` and waits until a sample is understood. The samples are plain text and disagree (16 rows stated, 4 written), so their origin and form stay unconfirmed. Several colours, jacquard, seamless and shaped fabric are refused because the samples do not show them. |
| D-028 | 2027-01-02 | The design page offers the trial files of D-027 too, to everyone who may download packages. This replaces "only the command line" in D-027 | The product owner can try their own designs in KnitPaint. The dialog and a text file in the ZIP say that nothing was tested. The person enters gauge, carrier, speed and stitch length; only a plainly stated gauge of the chosen machine is filled in. Designs with errors are refused, and so is everything the samples do not show. |

## Architecture baseline (accepted 2026-12-26)
| ID | Decision | Main alternative |
|---|---|---|
| P-001 | One modular backend | Microservices: more operational work without current benefit |
| P-002 | Separate Design IR and Machine IR | One IR: simpler now, but mixes design with machine behaviour |
| P-003 | Shared database with `company_id` and row-level security | Database per company: stronger separation, more operational work |
| P-004 | Python 3.12+, uv and pnpm | Python 3.11 with pip and npm |
| P-005 | Phase order in the roadmap | Accounts immediately after the engine |

## Open
| ID | Question | Blocks |
|---|---|---|
| O-001 | Machines: the product owner has two, gauge 10 and gauge 12, and names them "Shima 234 S"; the year matters little. Still open: the model name on the plate (probably SES234-S), which of the two knits beanies, and the number of yarn carriers. Needle count and carriers must come from the machine or its manual | Machine profile |
| O-002 | Design software: the product owner names "Knit Paint A52 SDK" and needs a `.dat` file. Needed: a small `.dat` file saved there, with a picture of the same pattern, and whether the program also opens an indexed BMP. Received on 2027-01-02: a `.000` and a `.DOT` text file. Open: which file the machine takes, why the `.000` file has 4 of 16 rows, how colours are written, and whether our trial files open in KnitPaint | The `.dat` file (D-025), final grid file format |
| O-011 | For the plain beanies: knitting structure, stitches and rows per 10 cm, and how the crown is closed. Stated on 2027-01-02: the beanies are knitted flat and sewn at the side, so machine files for seamless beanies come later | Confirming plain beanie patterns |
| O-004 | A shareable sample program with photos and gauge | Phase 1 acceptance test |
| O-005 | A technician to review patterns and knit samples | Phase 1 completion |
| O-008 | AI provider in the long term: pay for Claude, or run a free model (D-022). Data terms for customer descriptions, and for photos | Using descriptions with real customers; photo analysis by a provider |
| O-014 | Licence of the free model. Llama 3.1 has its own community licence, which asks among other things for a visible "Built with Llama"; the full text must be checked. Also where the model runs for customers, because it needs a graphics card | Offering the free model to customers |
| O-009 | Legal position on creating SHIMA SEIKI files | Phase 5 |
| O-012 | Development database: the approved plan said Docker. Docker Desktop did not start on the current PC, so a separate local PostgreSQL server is used for now. Keep it, or return to Docker | Nothing; to be confirmed |
| O-013 | E-mail provider. Messages are only written to `output/mail` until then | Public launch |
| O-010 | Hosting region and data-protection requirements | Public launch |
