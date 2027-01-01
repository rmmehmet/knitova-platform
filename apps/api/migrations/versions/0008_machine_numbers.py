"""The needles and yarn carriers of a machine, when they are known."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    op.add_column("machines", sa.Column("needles", sa.Integer))
    op.add_column("machines", sa.Column("yarn_carriers", sa.Integer))


def downgrade() -> None:
    op.drop_column("machines", "yarn_carriers")
    op.drop_column("machines", "needles")
