# Machine integration

## Current position
**No verified machine output exists.** The first release provides a technician handoff. On request the command line and the design page also write **trial files** in the form of two samples (D-027, D-028). They are at level 0 below and must not be sent to a machine.

## Trial files
| Seen in the samples | Our reading, unconfirmed |
|---|---|
| `1` and `2` in `.DOT`, `F1` and `B2` in `.000`, in the same order | Front and back stitch |
| `Y3`, `S10`, `V1` | Carrier, stitch length and speed, as in the header |
| First row of both files | First row knitted |
| 16 rows stated, 4 written in `.000` | Unknown. We write every row |

Front stitches side by side (`F1F1`) do not occur in the samples. Cast-on, waste yarn and bind-off are missing. Several colours, jacquard, seamless and shaped fabric are refused. The program reproduces the sample `.DOT` file exactly, and the header and the four rows of the `.000` file.

## Target machine
| Item | Value |
|---|---|
| Manufacturer | SHIMA SEIKI |
| Machines | Two, gauge 10 and gauge 12, stated by the product owner on 2027-01-02. Model "Shima 234 S", probably SES234-S; plate not seen (O-001) |
| Knitting width | 90 inches according to web text pasted by the product owner; unconfirmed |
| Yarn carriers | Unconfirmed. The same text says 16; used-machine listings found earlier gave 13, 14 and 16 |
| Software and version | The product owner names "Knit Paint A52 SDK"; unconfirmed (O-002) |
| Importable image or grid formats | A KnitPaint `.dat` file is wanted (D-025); format not published, no sample yet. A `.000` and a `.DOT` text file were received on 2027-01-02, stated to come from KnitPaint |

Nothing above is filled in for the user. The company enters needles and carriers itself, and designs are checked against those numbers (D-026).

## Handoff package
- **Grid images:** one per section, indexed colour, one pixel per stitch, first knitted row at the bottom, no smoothing. PNG is provisional until O-002 is answered.
- **Design IR (JSON):** complete structured pattern.
- **Technical sheet (PDF):** counts, layers, turn-up, crown closing, gauge, target and calculated size, yarns, sections, the machine as entered by the company, all warnings, and the checks that did not run. Turkish by default, English on request.
- **Preview (HTML):** the pattern with real stitch proportions; opens in any browser without internet.

A pattern with errors produces no package.

Every sheet states: **"Requires technician review – not a machine program."**

## Research so far (2026-12-26)
| Finding | Confidence |
|---|---|
| No public SHIMA SEIKI specification for DAT files was found | Limited search; absence is not proof |
| Carnegie Mellon's converter for SHIMA machines is private at SHIMA SEIKI's request | From a search summary of [Knitout backends](https://knit.work/knitout-backends); not confirmed on the page |
| An MIT-licensed, pre-alpha Python converter to DAT exists. Support for our machine is unknown | Licence and status confirmed on [PyPI](https://pypi.org/project/knitout-to-dat-python/); not tested or reviewed |
| A hobby project reports reading KnitPaint `.dat` files, and opening an indexed BMP in KnitPaint A-51 | Its own claim, seen in a web search on 2027-01-02: [Knit_AI_Studio](https://github.com/davidngo242/Knit_AI_Studio/pull/130). Not tested, licence not checked, other program version |
| KnitPaint-Online was released in June 2025 and generates knitting data from styles and dimensions | [Trade press](https://www.knittingindustry.com/shima-seiki-launches-knitpaintonline), via search summary |

An open-source licence does not settle SHIMA SEIKI's own rights or contract terms. Take legal advice and consider approaching SHIMA SEIKI for an official route before Phase 5.

## Adapter boundary (Phase 5)
An adapter will take Design IR and a verified machine profile, then: check support, lower to Machine IR, produce files, and check them. It returns files plus a report, or errors; never a partial file presented as valid.

Every profile value records its source, such as a manual, nameplate or factory test. Knitout, a public knitting instruction format, will be evaluated as an interchange option for the Machine IR.

## Validation levels
| Level | Evidence |
|---|---|
| 0. Generated | Our own checks passed |
| 1. Technician reviewed | Named reviewer and date |
| 2. Software accepted | Opened and processed in the exact software version |
| 3. Sample knitted | Machine, yarn, settings, measurements and photos recorded |
| 4. Production approved | Approved by the factory for that design, machine and yarn |

A level applies only to the exact design version, machine and software tested.

## Confidential material
Store factory programs and manuals only in the git-ignored `private/` folder. Obtain permission before using a sample.
