# AI Engine

Turns natural language into a proposed Design Spec that the user confirms. Never produces stitches or machine commands.

**Status:** reads typed descriptions of a beanie. Measured with a free local model; Claude was never run. See [AI and Vision Engines](../../docs/AI_ENGINE.md).

| Module | Purpose |
|---|---|
| `provider.py` | What a language model must return, and its errors |
| `instructions.py` | What every model is told |
| `local.py` | A free model that Ollama runs on this computer |
| `claude.py` | Claude as the provider |
| `proposal.py` | Checks a reading and turns it into a proposal |
| `evaluation.py` | Measures a model with known descriptions |

`evaluation/descriptions.toml` holds invented descriptions. Improve instructions only with its `tuning` part; `check` is for measuring. From the repository root, with Ollama running:

```bash
python evaluate_ai.py llama3.1:8b
```
