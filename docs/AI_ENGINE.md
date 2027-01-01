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

Built so far (D-024): the user marks one beanie or one motif, and ordinary image processing reads it on our own computer. Perspective is not corrected, so the photo must be taken from directly above. Finding the product and motif automatically, and combining several photos, are not built.

## Language flow (Phase 4)
Text → model → proposed Design Spec → schema and range checks → clarification for missing or conflicting values → user confirmation.

This works on the design screen ("Describe in words"), once a local model or a key is set up:
- The model returns each value with the words it is based on. A value whose words are not in the description is not proposed, and neither is a length or rib that differs from the figures in those words.
- The model repeats sizes as stated. Our code converts a finished size to the open fabric: width × 2, and length × the number of layers, with the turn-up unfolded.
- Values that are missing, contradictory, ambiguous or impossible are listed instead of guessed.
- The user chooses the values. They enter the form and follow the normal calculation. A gauge stays `estimated`.

**Measured on 2027-01-02** with the 14 invented `check` descriptions in `packages/ai_engine/evaluation`, on the development PC:

| Model | Descriptions without a mistake | Values right | Missed | Wrong or invented | Usual time |
|---|---|---|---|---|---|
| `llama3.1:8b` | 10 of 14 | 35 of 38 | 1 | 4 | 18 s |
| `mistral` (7B) | 3 of 14 | 19 of 38 | 14 | 6 | 16 s |

Typical mistakes of `llama3.1:8b`: plain knitting that nobody stated, a rib read as plain, width and length mixed up, and a striped beanie read as one colour. The set is small and written by us, so it does not show how real descriptions are read. Claude was not measured.

The model may not output stitch grids, needle operations or machine files, or mark a value as `user_confirmed`.

## Design Spec values
Each value carries `value`, `unit`, `source` (`estimated`, `user_confirmed` or `default`) and optional `confidence`.

## Provider rules
- The provider sits behind an interface. A free model on our own computer (D-023) is used when `KNITOVA_LOCAL_MODEL` names one, otherwise Claude (D-022). The design screen says which.
- The local model is only reached at `127.0.0.1`. Ollama's cloud models are refused.
- Claude receives only the description. The key is `KNITOVA_ANTHROPIC_API_KEY` in `.env`; keys of other programs are not used. Without a model and a key nothing is sent.
- If Claude declines by mistake, another Claude model of the same provider may answer.
- Customer images are sent only under agreed data-handling terms.
- Record model, prompt version and cost per request, without logging private content.
- Set usage limits per company.
- If a model is unavailable, manual entry still works.

## Evaluation
Build a test set of permitted photos with technician-approved patterns. Measure colour, motif and field accuracy before changing a model or prompt.
