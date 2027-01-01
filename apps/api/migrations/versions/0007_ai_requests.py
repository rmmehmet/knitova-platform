"""Requests to the language model: who, when, which model and how much, never the description."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    op.create_table(
        "ai_requests",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True),
        sa.Column(
            "company_id",
            sa.Uuid,
            sa.ForeignKey("companies.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("user_id", sa.Uuid, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("prompt_version", sa.Text, nullable=False),
        sa.Column("result", sa.Text, nullable=False),
        sa.Column("model", sa.Text),
        sa.Column("input_tokens", sa.Integer),
        sa.Column("output_tokens", sa.Integer),
        sa.Index("ai_requests_company", "company_id", "at"),
        sa.CheckConstraint(
            "result IN ('started', 'answered', 'unavailable', 'refused', 'invalid')",
            name="ai_requests_result",
        ),
    )
    op.execute("ALTER TABLE ai_requests ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ai_requests FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY own ON ai_requests"
        " USING (company_id = nullif(current_setting('app.company_id', true), '')::uuid)"
    )
    # The result is added after the answer. Who asked and when never changes.
    op.execute("GRANT SELECT, INSERT ON ai_requests TO knitova_app")
    op.execute(
        "GRANT UPDATE (result, model, input_tokens, output_tokens) ON ai_requests TO knitova_app"
    )


def downgrade() -> None:
    op.drop_table("ai_requests")
