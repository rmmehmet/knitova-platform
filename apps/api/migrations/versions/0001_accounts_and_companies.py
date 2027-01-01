"""Accounts, companies and memberships."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None

ROLES = "'owner', 'admin', 'designer', 'technician', 'viewer'"


def _time(name: str, *, default: bool = False, nullable: bool = False) -> sa.Column[object]:
    return sa.Column(
        name,
        sa.DateTime(timezone=True),
        nullable=nullable,
        server_default=sa.func.now() if default else None,
    )


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("email", sa.Text, nullable=False, unique=True),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("password_hash", sa.Text, nullable=False),
        _time("confirmed_at", nullable=True),
        _time("created_at", default=True),
        sa.CheckConstraint("email = lower(email)", name="users_email_lower"),
    )
    op.create_table(
        "sessions",
        sa.Column("token_hash", sa.LargeBinary, primary_key=True),
        sa.Column(
            "user_id",
            sa.Uuid,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        _time("created_at", default=True),
        _time("expires_at"),
    )
    op.create_table(
        "email_tokens",
        sa.Column("token_hash", sa.LargeBinary, primary_key=True),
        sa.Column(
            "user_id",
            sa.Uuid,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("purpose", sa.Text, nullable=False),
        _time("expires_at"),
        sa.CheckConstraint("purpose IN ('confirm', 'reset')", name="email_tokens_purpose"),
    )
    op.create_table(
        "attempts",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("key", sa.LargeBinary, nullable=False, index=True),
        _time("at", default=True),
    )
    op.create_table(
        "companies",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("slug", sa.Text, nullable=False, unique=True),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("country", sa.Text, nullable=False),
        _time("created_at", default=True),
    )
    op.create_table(
        "memberships",
        sa.Column(
            "company_id",
            sa.Uuid,
            sa.ForeignKey("companies.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("user_id", sa.Uuid, sa.ForeignKey("users.id"), primary_key=True, index=True),
        sa.Column("role", sa.Text, nullable=False),
        _time("joined_at", default=True),
        sa.CheckConstraint(f"role IN ({ROLES})", name="memberships_role"),
    )

    user = "nullif(current_setting('app.user_id', true), '')::uuid"
    company = "nullif(current_setting('app.company_id', true), '')::uuid"
    member = (
        "EXISTS (SELECT 1 FROM memberships"
        f" WHERE memberships.company_id = companies.id AND memberships.user_id = {user})"
    )
    for table in ("companies", "memberships"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    # Reading needs the user or the company; writing always needs the company.
    op.execute(f"CREATE POLICY read ON companies FOR SELECT USING (id = {company} OR {member})")
    op.execute(f"CREATE POLICY write ON companies USING (id = {company})")
    op.execute(
        "CREATE POLICY read ON memberships FOR SELECT"
        f" USING (company_id = {company} OR user_id = {user})"
    )
    op.execute(f"CREATE POLICY write ON memberships USING (company_id = {company})")

    op.execute("GRANT USAGE ON SCHEMA public TO knitova_app")
    op.execute("GRANT SELECT, INSERT, UPDATE ON users, companies TO knitova_app")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE"
        " ON sessions, email_tokens, attempts, memberships TO knitova_app"
    )


def downgrade() -> None:
    op.execute("DROP POLICY read ON companies")  # It reads memberships.
    for table in ("memberships", "companies", "attempts", "email_tokens", "sessions", "users"):
        op.drop_table(table)
