# Machine Engine

Machine files, one isolated module per manufacturer.

**Status:** trial only. `shima_trial.py` writes `.000` and `.DOT` files in the form of one pair of samples from the product owner. They are **not machine programs**: never opened in KnitPaint by us, never knitted. The guesses are listed at the top of the module. Machine IR and verified machine profiles do not exist yet.

```bash
python knitova.py fixtures/example/trial.toml --machine-trial 12 3 1 10
```

The four numbers are machine gauge, yarn carrier, speed and stitch length. There are no defaults.
