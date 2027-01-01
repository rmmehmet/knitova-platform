"""Invitations, projects, designs and their versions."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"

ROLES = "'owner', 'admin', 'designer', 'technician', 'viewer'"
TABLES = ("invitations", "projects", "designs", "design_versions")


def _time(name: str, *, default: bool = False) -> sa.Column[object]:
    return sa.Column(
        name,
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now() if default else None,
    )


def _company() -> sa.Column[object]:
    return sa.Column(
        "company_id",
        sa.Uuid,
        sa.ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
    )


def upgrade() -> None:
    op.create_table(
        "invitations",
        sa.Column("id", sa.Uuid, primary_key=True),
        _company(),
        sa.Column("email", sa.Text, nullable=False),
        sa.Column("role", sa.Text, nullable=False),
        sa.Column("token_hash", sa.LargeBinary, nullable=False, unique=True),
        _time("created_at", default=True),
        _time("expires_at"),
        sa.UniqueConstraint("company_id", "email"),
        sa.CheckConstraint(f"role IN ({ROLES})", name="invitations_role"),
    )
    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid, primary_key=True),
        _company(),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("customer", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        _time("created_at", default=True),
        sa.UniqueConstraint("company_id", "id"),
    )
    op.create_table(
        "designs",
        sa.Column("id", sa.Uuid, primary_key=True),
        _company(),
        sa.Column("project_id", sa.Uuid, nullable=False),
        sa.Column("status", sa.Text, nullable=False),
        _time("created_at", default=True),
        sa.UniqueConstraint("company_id", "id"),
        # The company is part of the key, so a design cannot point into another company.
        sa.ForeignKeyConstraint(
            ["company_id", "project_id"],
            ["projects.company_id", "projects.id"],
            ondelete="CASCADE",
        ),
        sa.Index("designs_project", "company_id", "project_id"),
        sa.CheckConstraint("status IN ('draft', 'in_review', 'approved')", name="designs_status"),
    )
    op.create_table(
        "design_versions",
        sa.Column("design_id", sa.Uuid, primary_key=True),
        sa.Column("number", sa.Integer, primary_key=True),
        sa.Column("company_id", sa.Uuid, nullable=False),
        _time("saved_at", default=True),
        sa.Column("author_id", sa.Uuid, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("settings", sa.JSON, nullable=False),
        sa.Column("motif", sa.LargeBinary),
        sa.ForeignKeyConstraint(
            ["company_id", "design_id"],
            ["designs.company_id", "designs.id"],
            ondelete="CASCADE",
        ),
        sa.Index("design_versions_design", "company_id", "design_id"),
        sa.CheckConstraint("number > 0", name="design_versions_number"),
    )

    company = "nullif(current_setting('app.company_id', true), '')::uuid"
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY own ON {table} USING (company_id = {company})")
    # An invited person is not a member yet, and sees only the invitation of their link.
    op.execute(
        "CREATE POLICY link ON invitations FOR SELECT"
        " USING (encode(token_hash, 'hex') = current_setting('app.invitation', true))"
    )

    op.execute("GRANT SELECT, INSERT, DELETE ON invitations TO knitova_app")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON projects, designs TO knitova_app")
    # A saved version never changes. It disappears only together with its design.
    op.execute("GRANT SELECT, INSERT ON design_versions TO knitova_app")


def downgrade() -> None:
    for table in reversed(TABLES):
        op.drop_table(table)
