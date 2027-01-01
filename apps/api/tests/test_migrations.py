from sqlalchemy import inspect
from sqlalchemy.engine import Engine

from knitova_api.migrate import downgrade, upgrade


def test_structure_can_be_removed_and_created_again(database: Engine) -> None:
    downgrade()
    assert inspect(database).get_table_names() == ["alembic_version"]
    upgrade()
    assert "memberships" in inspect(database).get_table_names()
