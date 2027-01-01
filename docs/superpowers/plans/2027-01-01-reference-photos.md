# Reference Photos of a Design: Implementation Plan

**Status:** completed on 2027-01-01 with option A. Added: the view of a photo can be corrected, and a small copy is stored for the overview.

**Goal:** People attach product photos to a design (front, side, back, top) and see them beside the knitting drawing. Everyone in the company sees the same photos.

**Spec:** [API_DESIGN.md](../../API_DESIGN.md), [DATABASE_DESIGN.md](../../DATABASE_DESIGN.md), D-014.

**Not in this plan:** reading size, colour or structure from a photo. The photos are only shown; the interface says so. Analysis follows its own plan once suitable photos exist.

## Decision: where photo files are kept during development
| Option | For | Against |
|---|---|---|
| **A. A private folder on this computer, behind a small storage interface (recommended)** | Nothing new to install. The server storage replaces only this part later | The switch to S3-compatible storage is work that remains, before the system is published |
| B. An S3-compatible server on this computer now, as in the tech stack | Same as later in production | Another service to install, start and protect; Docker does not start on this PC (O-012) |

## Constraints
- Only PNG and JPEG, at most 20 MB and 40 megapixels, checked with the existing `vision_engine` reader.
- The API stores a newly encoded copy, never the received file. Location and camera data are removed.
- The folder is git-ignored and is never served directly. Every photo is read through the API after the membership check.
- File names come from the server, never from the person.
- At most 12 photos for each design. Deleting a design or project also removes its files.
- Adding and removing photos follows the permission to edit designs and is recorded in the activity.

## Tasks
Each task: tests first, then code, then all checks.

1. **Storage and table.** `assets` table with forced row-level security; storage interface with the folder behind it. Proves: unsafe, damaged and too large files are refused; stored copies hold no location data; no file stays behind after a refusal or deletion.
2. **API.** Add, list, read and remove the photos of a design, each with a view (front, side, back, top, detail). Proves: every role against every action; 404 across companies, for the picture itself too.
3. **Web interface.** Photos in the design screen: add by choosing or dropping files, progress, enlarge, remove. Works on a phone.
4. **Finish.** Walk through with two people in both languages. Update the documents.

## Done when
One person adds four photos to a design, a colleague in another browser sees them, and a person from another company cannot open any of them.
