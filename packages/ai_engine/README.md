# AI Engine

Turns natural language into a proposed Design Spec that the user confirms. Never produces stitches or machine commands.

**Status:** reads typed descriptions of a beanie. Tested with prepared answers only, not yet with a real model. See [AI and Vision Engines](../../docs/AI_ENGINE.md).

| Module | Purpose |
|---|---|
| `provider.py` | What a language model must return, and its errors |
| `claude.py` | Claude as the provider |
| `proposal.py` | Checks a reading and turns it into a proposal |
