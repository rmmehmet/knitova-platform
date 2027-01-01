"""Start the local API from the repository, without installing it."""

import sys
from pathlib import Path

import uvicorn

_ROOT = Path(__file__).resolve().parent
sys.path[:0] = [
    str(_ROOT / "apps" / "api"),
    *(
        str(_ROOT / "packages" / name)
        for name in ("handoff", "knit_engine", "pipeline", "vision_engine")
    ),
]

from knitova_api.main import app

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
