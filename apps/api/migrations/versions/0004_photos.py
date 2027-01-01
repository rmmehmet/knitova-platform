"""Reference photos of a design. The files themselves are kept outside the database."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.create_table(
        "assets",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("company_id", sa.Uuid, nullable=False),
        sa.Column("design_id", sa.Uuid, nullable=False),
        sa.Column("view", sa.Text, nullable=False),
        sa.Column("width", sa.Integer, nullable=False),
        sa.Column("height", sa.Integer, nullable=False),
        sa.Column("sha256", sa.Text, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["company_id", "design_id"],
            ["designs.company_id", "designs.id"],
            ondelete="CASCADE",
        ),
        sa.Index("assets_design", "company_id", "design_id"),
        sa.CheckConstraint(
            "view IN ('front', 'side', 'back', 'top', 'detail')", name="assets_view"
        ),
    )
    op.execute("ALTER TABLE assets ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE assets FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY own ON assets"
        " USING (company_id = nullif(current_setting('app.company_id', true), '')::uuid)"
    )
    # A stored picture never changes; only what it shows can be corrected.
    op.execute("GRANT SELECT, INSERT, DELETE, UPDATE (view) ON assets TO knitova_app")


def downgrade() -> None:
    op.drop_table("assets")
