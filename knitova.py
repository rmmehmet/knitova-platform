"""Run the command-line tool from the repository, without installing it."""

import sys
from io import TextIOWrapper
from pathlib import Path

_PACKAGES = Path(__file__).resolve().parent / "packages"
sys.path[:0] = [
    str(_PACKAGES / name)
    for name in ("handoff", "knit_engine", "machine_engine", "pipeline", "vision_engine")
]

from pipeline.command import main

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, TextIOWrapper):
            stream.reconfigure(encoding="utf-8")  # Git Bash expects UTF-8 on Windows.
    sys.exit(main())
