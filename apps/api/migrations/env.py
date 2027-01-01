from alembic import context
from sqlalchemy import create_engine

from knitova_api.config import Settings
from knitova_api.database import metadata

engine = create_engine(Settings().migration_database_url.get_secret_value(), hide_parameters=True)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
