"""Make or remove a platform admin: python platform_admin.py add|remove <e-mail address>."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(_ROOT / "apps" / "api")]

from knitova_api.platform.command import main

if __name__ == "__main__":
    main()
