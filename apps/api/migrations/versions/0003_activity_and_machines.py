"""The activity of a company, and its machines."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"

TABLES = ("audit_logs", "machines")


def _company() -> sa.Column[object]:
    return sa.Column(
        "company_id", sa.Uuid, sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )


def _now(name: str) -> sa.Column[object]:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def upgrade() -> None:
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True),
        _company(),
        _now("at"),
        sa.Column("actor_id", sa.Uuid, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("target", sa.Text, nullable=False),
        sa.Column("role", sa.Text),
        sa.Index("audit_logs_company", "company_id", "id"),
    )
    op.create_table(
        "machines",
        sa.Column("id", sa.Uuid, primary_key=True),
        _company(),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("manufacturer", sa.Text, nullable=False),
        sa.Column("model", sa.Text, nullable=False),
        sa.Column("gauge", sa.Text, nullable=False),
        _now("created_at"),
        sa.Index("machines_company", "company_id"),
    )
    company = "nullif(current_setting('app.company_id', true), '')::uuid"
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY own ON {table} USING (company_id = {company})")
    # What happened stays as it was written.
    op.execute("GRANT SELECT, INSERT ON audit_logs TO knitova_app")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON machines TO knitova_app")


def downgrade() -> None:
    for table in TABLES:
        op.drop_table(table)
