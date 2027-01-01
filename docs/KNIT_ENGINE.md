# Knit Engine

A deterministic Python library: the same input and engine version always give the same Design IR.

## Terms
- **Wale:** a vertical column of stitches. **Course:** a horizontal row.
- **Gauge (fabric):** wales and courses per 10 cm, measured on a relaxed swatch. This is different from the **machine gauge** (needles per inch).
- **Float:** yarn passing behind stitches where its colour is not used.

## Stitch calculations
```
stitches = width_mm  / 100 × wales_per_10cm
rows     = height_mm / 100 × courses_per_10cm
```
Example: 500 mm × 50 mm at 20 wales and 28 courses per 10 cm gives 100 stitches × 14 rows.

Results are rounded to the nearest whole number (halves up), then to the nearest allowed multiple for rib or motif repeats. The engine reports the resulting size and its difference from the request; it never changes size silently. Seam allowance is a separate, visible value.

Stitches are usually not square. An image must be resampled using the stitch proportions, or the motif will look stretched when knitted.

## Colour mapping
1. Convert to a perceptual colour space (CIELAB).
2. Reduce to the number of yarn colours the user allows. No randomness is used, so results repeat.
3. Give each stitch the most common colour among 64 evenly spaced samples beneath it. Dithering is off: it creates isolated stitches. Lines thinner than about half a stitch can disappear.
4. Let the user map each result to a real yarn: name, code and screen colour (`motif.yarns` in the settings).

The order of the colours can change with the size or gauge, so a yarn is tied to the motif colour itself and not to its number. It is found again by the nearest colour (CIELAB distance up to 10). If a stated yarn finds no colour, or two find the same one, the settings are refused instead of guessing. The screen colour changes only what is shown, never a stitch.

## Motif placement
The user gives the motif width in stitches; its height follows from the gauge. A motif is centred once or repeated from row 0, stitch 0. If a repeat does not fit, it is cut at the far edge and the leftover stitches and rows are reported.

A motif may carry a grid corrected by hand (`motif.grid` in the settings): its colours, and one text for each row with the first knitted row first. Each character is a colour position from 0, as a hexadecimal digit. The corrected grid replaces the one made from the image, so every repeat changes (D-017). It keeps its stitches and rows when the gauge changes; the number of rows that the image would need is reported with it.

## Design IR, version 0.3
| Field | Meaning |
|---|---|
| `schema_version` | Version of this format; unknown versions are rejected |
| `construction` | `flat_seamed` or `seamless` |
| `seam_stitches_per_side` | Extra stitches for the seam, not in the grid |
| `palette` | Colour index, display colour, optional yarn reference |
| `sections` | In knitting order: optional cuff, one body, any number of crown sections |
| `sections[].gauge` | Wales and courses per 10 cm, with source; separate for each section because structures differ in density |
| `sections[].structure` | For example rib or jacquard, with parameters |
| `sections[].cells` | Row-major grid of colour indices |
| `sections[].shaping_from_previous` | Stated change in width from the previous section |
| `inner_layer_rows` | Rows folded inside a double-layer beanie, starting at row 0; 0 means one layer. Always stated |
| `turn_up_rows` | Rows folded outwards, measured from the bottom edge; part of the grid, not extra |
| `crown_closing` | Darts, gathered or seam, done after knitting; empty means not stated |
| `engine_version`, `provenance` | Not implemented yet: engine version, source image hashes and settings |

**Construction:** `flat_seamed` or `seamless`. In a seamless section the last column is next to the first, so floats and motifs continue across the edge. In a flat section they stop there.

**Layers:** the grid is the whole fabric before folding. In a double-layer beanie the bottom edge is at row `inner_layer_rows` and both fabric ends meet at the crown.

**Coordinates:** row 0 is the first course knitted; column 0 is the left edge seen from the technical face. Display and image exports place row 0 at the bottom. Sections may have different widths; shaping between them is explicit, never inferred.

Per-stitch structures such as cables are a later schema extension.

## Validation
Each message has a code, severity, location, plain explanation and suggested fix. Errors block export; warnings appear on the technical sheet.

| Check | Limit comes from |
|---|---|
| Grid shape and colour indices are valid | Schema |
| Section widths and declared shaping agree | Schema |
| Seamless patterns have no seam stitches | Schema |
| Colours per course | User setting, later machine profile |
| Float length, where the structure has floats | User setting, technician-reviewed |
| Isolated stitches: no neighbour of the same colour | Always checked |
| Repeat divides the width | Structure parameters |
| Gauge is estimated, not confirmed | Provenance |
| Stitches fit the needles; colours fit the yarn carriers | Numbers the company entered for the chosen machine (D-026) |
| Every other limit of the machine | Verified machine profile only |

A float is the gap between two uses of a colour in a row. In a flat section, stitches before the first use and after the last use are not counted. If the user gives no limit, that check is reported as **not checked**. These rules still need a technician's review.

**Needles** are those of one bed that one piece of fabric can use. Stitches are counted with the seam stitches of both sides. A flat plain or jacquard section that needs more is an error. A seamless section or a rib can use both beds: up to twice the number is a warning for the technician, more is an error. **Carriers:** every colour used in the pattern needs one; more colours than carriers is an error. Waste, draw and elastic yarns are not counted. These rules also need a technician's review.

A number that is not entered is reported as **not checked**. Without a verified machine profile, the other machine limits report **not checked**, never **passed**.

## Test priorities
Rounding and repeats, orientation, colour mapping, float detection at edges, schema round trips, repeatability, and property tests such as "resizing never introduces a colour outside the palette".
