"""Measure a local model with the prepared descriptions: python evaluate_ai.py <model>."""

import argparse
import sys
import tomllib
from io import TextIOWrapper
from pathlib import Path

_ENGINE = Path(__file__).resolve().parent / "packages" / "ai_engine"
sys.path.insert(0, str(_ENGINE))

from ai_engine.evaluation import Example, measure
from ai_engine.local import LocalProvider


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", help="a model that Ollama has on this computer")
    parser.add_argument("--set", choices=("tuning", "check"), default="check")
    options = parser.parse_args()
    data = tomllib.loads((_ENGINE / "evaluation" / "descriptions.toml").read_text("utf-8"))
    examples = [Example(**example) for example in data[options.set]]
    score = measure(examples, LocalProvider(options.model))
    print("\n".join(score.notes))
    print(
        f"\n{options.model}, {options.set}: {score.perfect} of {len(examples)} without a mistake;"
        f" values: {score.marks['right']} right, {score.marks['missed']} missed,"
        f" {score.marks['wrong']} wrong; {score.failed} without an answer;"
        f" median {sorted(score.seconds)[len(score.seconds) // 2]:.1f} s,"
        f" longest {max(score.seconds):.1f} s"
    )


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, TextIOWrapper):
            stream.reconfigure(encoding="utf-8")  # Git Bash expects UTF-8 on Windows.
    main()
