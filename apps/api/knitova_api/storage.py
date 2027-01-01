"""Private files. Only this module knows where they are kept.

For now this is a folder on this computer. Before the system is published, S3-compatible storage
replaces the three functions. Names are made by the API, never by a person.
"""

import logging
import time
from collections.abc import Iterable

from knitova_api.config import ROOT

FOLDER = ROOT / ".storage"

_log = logging.getLogger(__name__)


def save(name: str, data: bytes) -> None:
    path = FOLDER / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def read(name: str) -> bytes:
    return (FOLDER / name).read_bytes()


def remove(names: Iterable[str]) -> None:
    """Names without a file are ignored."""
    for name in names:
        # Windows refuses to delete a file while someone is reading it.
        for _ in range(10):
            try:
                (FOLDER / name).unlink(missing_ok=True)
                break
            except PermissionError:
                time.sleep(0.05)
        else:
            _log.error("A file without a record stays behind: %s", name)
