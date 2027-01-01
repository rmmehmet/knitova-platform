"""Start the local API and its development database, without installing them."""

import sys
from pathlib import Path

import uvicorn

_ROOT = Path(__file__).resolve().parent
sys.path[:0] = [
    str(_ROOT / "apps" / "api"),
    str(_ROOT / "infra"),
    *(
        str(_ROOT / "packages" / name)
        for name in (
            "ai_engine",
            "handoff",
            "knit_engine",
            "machine_engine",
            "pipeline",
            "vision_engine",
        )
    ),
]

import dev_database

if __name__ == "__main__":
    dev_database.prepare()

    # These read the .env file, which the first start has just written.
    from knitova_api.main import app
    from knitova_api.migrate import upgrade

    upgrade()
    # The web interface reuses connections for about 5 seconds. The API must not close them first,
    # or a request sent at that moment fails.
    uvicorn.run(app, host="127.0.0.1", port=8000, timeout_keep_alive=75)
