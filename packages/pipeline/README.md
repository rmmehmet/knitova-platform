# Pipeline

Builds a beanie pattern from a settings file and writes its handoff package. Connects the other packages and contains no textile rules of its own.

**Status:** works for plain and patterned beanies. Photo analysis is not connected yet. Examples are in [`fixtures/example`](../../fixtures/example).

```bash
python knitova.py fixtures/example/plain.toml
```

Options: `--output`, `--overwrite`, `--language en`, `--machine-trial` (see [Machine Engine](../machine_engine/README.md)).
