"""Platform admins, logins, and what the admin panel may read about all companies."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"

# The functions below belong to the owner of the tables. These tables hide their rows from the
# owner too, so it needs a policy of its own. The application role gets nothing from it.
READ_BY_OWNER = (
    "companies",
    "memberships",
    "projects",
    "designs",
    "design_versions",
    "audit_logs",
)
ADMIN = (
    "EXISTS (SELECT 1 FROM platform_admins AS own WHERE own.user_id"
    " = nullif(current_setting('app.user_id', true), '')::uuid)"
)
# Names, addresses, roles, times and counts. Never add the content of a design, nor its name.
FUNCTIONS = {
    "platform_companies()": (
        """
        id uuid, name text, country text, created_at timestamptz,
        members bigint, projects bigint, designs bigint, versions bigint
        """,
        f"""
        SELECT c.id, c.name, c.country, c.created_at,
            (SELECT count(*) FROM memberships AS m WHERE m.company_id = c.id),
            (SELECT count(*) FROM projects AS p WHERE p.company_id = c.id),
            (SELECT count(*) FROM designs AS d WHERE d.company_id = c.id),
            (SELECT count(*) FROM design_versions AS v WHERE v.company_id = c.id)
        FROM companies AS c WHERE {ADMIN} ORDER BY c.created_at DESC
        """,
    ),
    "platform_people()": (
        """
        id uuid, name text, email text, confirmed boolean, platform_admin boolean,
        created_at timestamptz, company_id uuid, company text, role text
        """,
        f"""
        SELECT u.id, u.name, u.email, u.confirmed_at IS NOT NULL,
            EXISTS (SELECT 1 FROM platform_admins AS a WHERE a.user_id = u.id),
            u.created_at, c.id, c.name, m.role
        FROM users AS u
        LEFT JOIN memberships AS m ON m.user_id = u.id
        LEFT JOIN companies AS c ON c.id = m.company_id
        WHERE {ADMIN} ORDER BY u.created_at DESC, u.id, c.name, c.id
        """,
    ),
    "platform_activity(before bigint, most integer)": (
        "id bigint, at timestamptz, company text, actor text, kind text",
        f"""
        SELECT l.id, l.at, c.name, u.name, l.kind
        FROM audit_logs AS l
        JOIN companies AS c ON c.id = l.company_id
        JOIN users AS u ON u.id = l.actor_id
        WHERE {ADMIN} AND (before IS NULL OR l.id < before)
        ORDER BY l.id DESC LIMIT most
        """,
    ),
    "platform_logins(before bigint, most integer)": (
        "id bigint, at timestamptz, name text, email text, worked boolean",
        f"""
        SELECT l.id, l.at, u.name, u.email, l.worked
        FROM logins AS l LEFT JOIN users AS u ON u.id = l.user_id
        WHERE {ADMIN} AND (before IS NULL OR l.id < before)
        ORDER BY l.id DESC LIMIT most
        """,
    ),
}


def _user(*, primary_key: bool = False) -> sa.Column[object]:
    return sa.Column(
        "user_id",
        sa.Uuid,
        sa.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=primary_key,
        index=not primary_key,
    )


def upgrade() -> None:
    now = sa.func.now()
    op.create_table(
        "platform_admins",
        _user(primary_key=True),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
    )
    op.create_table(
        "logins",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True),
        _user(),  # Empty when the address has no account.
        sa.Column("at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("worked", sa.Boolean, nullable=False),
    )
    # Only the command on the server, which signs in as the owner, changes who is an admin.
    op.execute("GRANT SELECT ON platform_admins TO knitova_app")
    op.execute("GRANT INSERT ON logins TO knitova_app")
    for table in READ_BY_OWNER:
        op.execute(f"CREATE POLICY platform ON {table} FOR SELECT TO CURRENT_USER USING (true)")
    for function, (columns, query) in FUNCTIONS.items():
        op.execute(
            f"CREATE FUNCTION {function} RETURNS TABLE ({columns}) LANGUAGE sql STABLE"
            f" SECURITY DEFINER SET search_path = public, pg_temp AS $${query}$$"
        )
        op.execute(f"REVOKE ALL ON FUNCTION {_signature(function)} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {_signature(function)} TO knitova_app")


def downgrade() -> None:
    for function in FUNCTIONS:
        op.execute(f"DROP FUNCTION {_signature(function)}")
    for table in READ_BY_OWNER:
        op.execute(f"DROP POLICY platform ON {table}")
    op.drop_table("logins")
    op.drop_table("platform_admins")


def _signature(function: str) -> str:
    return function.replace("before ", "").replace("most ", "")
