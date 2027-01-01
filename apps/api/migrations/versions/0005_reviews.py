"""The review steps of a design, each with an optional note."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.create_table(
        "reviews",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True),
        sa.Column("company_id", sa.Uuid, nullable=False),
        sa.Column("design_id", sa.Uuid, nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("status", sa.Text, nullable=False),
        sa.Column("note", sa.Text, nullable=False),
        sa.Column("author_id", sa.Uuid, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(
            ["company_id", "design_id"],
            ["designs.company_id", "designs.id"],
            ondelete="CASCADE",
        ),
        sa.Index("reviews_design", "company_id", "design_id"),
        sa.CheckConstraint("status IN ('draft', 'in_review', 'approved')", name="reviews_status"),
        sa.CheckConstraint("status <> 'draft' OR note <> ''", name="reviews_reason"),
    )
    op.execute("ALTER TABLE reviews ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE reviews FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY own ON reviews"
        " USING (company_id = nullif(current_setting('app.company_id', true), '')::uuid)"
    )
    # A step never changes afterwards.
    op.execute("GRANT SELECT, INSERT ON reviews TO knitova_app")


def downgrade() -> None:
    op.drop_table("reviews")
