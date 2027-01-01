# AI and Vision Engines

## Principle
Models propose; schemas check; users confirm; deterministic code calculates.

## What photos can and cannot provide
| Can estimate | Must be confirmed or entered |
|---|---|
| Visible colours, affected by lighting | Actual yarn and colour reference |
| Motif shape and placement | Hidden parts and exact repeat |
| Likely product type and cuff | Finished size, unless a scale reference exists |
| Possible stitch structure | Gauge, reverse structure, yarn count |

## Vision flow
1. Validate and re-encode the image; remove metadata such as location.
2. Correct perspective on the chosen region. A worn beanie is curved, so a flat front photo is preferred.
3. Extract colours and motif.
4. Return estimates with confidence and the image region used.

Phase 1 finds the product and motif automatically from one front photo, running locally. Phase 2 adds user-marked regions that are analysed separately. Combining several photos is Phase 4.

## Language flow (Phase 4)
Text → model → proposed Design Spec → schema and range checks → clarification for missing or conflicting values → user confirmation.

This works on the design screen ("Describe in words"), once a key is entered:
- The model returns each value with the words it is based on. A value whose words are not in the description is not proposed.
- The model repeats sizes as stated. Our code converts a finished size to the open fabric: width × 2, and length × the number of layers, with the turn-up unfolded.
- Values that are missing, contradictory, ambiguous or impossible are listed instead of guessed.
- The user chooses the values. They enter the form and follow the normal calculation. A gauge stays `estimated`.

**Not measured yet:** the tests use prepared answers. How well the model reads real descriptions is unknown until a key exists.

The model may not output stitch grids, needle operations or machine files, or mark a value as `user_confirmed`.

## Design Spec values
Each value carries `value`, `unit`, `source` (`estimated`, `user_confirmed` or `default`) and optional `confidence`.

## Provider rules
- The provider sits behind an interface. Claude is used for now (D-022); another one needs only a new class with the same `read` method.
- Only the description is sent. The key is `KNITOVA_ANTHROPIC_API_KEY` in `.env`; keys of other programs are not used. Without it nothing is sent.
- If the model declines by mistake, another Claude model of the same provider may answer.
- Customer images are sent only under agreed data-handling terms.
- Record model, prompt version and cost per request, without logging private content.
- Set usage limits per company.
- If a model is unavailable, manual entry still works.

## Evaluation
Build a test set of permitted photos with technician-approved patterns. Measure colour, motif and field accuracy before changing a model or prompt.
