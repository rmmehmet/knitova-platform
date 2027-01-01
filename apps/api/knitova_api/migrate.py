"""Change the database structure to the newest version."""

from alembic import command
from alembic.config import Config

from knitova_api.config import ROOT


def _config() -> Config:
    config = Config()
    config.set_main_option("script_location", str(ROOT / "apps" / "api" / "migrations"))
    return config


def upgrade() -> None:
    command.upgrade(_config(), "head")


def downgrade() -> None:
    """Remove every table and its data."""
    command.downgrade(_config(), "base")
