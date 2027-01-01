"""Database tables and transactions.

Row-level security reads the user and company of the current transaction. Without them, no
row that belongs to a company is visible.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import cache
from uuid import UUID

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    LargeBinary,
    MetaData,
    Table,
    Text,
    Uuid,
    create_engine,
    func,
    select,
)
from sqlalchemy.engine import Connection, Engine

from knitova_api.config import settings

metadata = MetaData()


def _time(name: str, *, default: bool = False) -> Column[object]:
    return Column(
        name,
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now() if default else None,
    )


users = Table(
    "users",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("email", Text, nullable=False, unique=True),
    Column("name", Text, nullable=False),
    Column("password_hash", Text, nullable=False),
    Column("confirmed_at", DateTime(timezone=True)),
    _time("created_at", default=True),
)
sessions = Table(
    "sessions",
    metadata,
    Column("token_hash", LargeBinary, primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    _time("created_at", default=True),
    _time("expires_at"),
)
email_tokens = Table(
    "email_tokens",
    metadata,
    Column("token_hash", LargeBinary, primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("purpose", Text, nullable=False),
    _time("expires_at"),
)
# The application reads this table. Only `platform_admin.py` changes it.
platform_admins = Table(
    "platform_admins",
    metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    _time("added_at", default=True),
)
logins = Table(
    "logins",
    metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), index=True),
    _time("at", default=True),
    Column("worked", Boolean, nullable=False),
)
attempts = Table(
    "attempts",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("key", LargeBinary, nullable=False, index=True),
    _time("at", default=True),
)
companies = Table(
    "companies",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("slug", Text, nullable=False, unique=True),
    Column("name", Text, nullable=False),
    Column("country", Text, nullable=False),
    _time("created_at", default=True),
)
memberships = Table(
    "memberships",
    metadata,
    Column("company_id", ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", ForeignKey("users.id"), primary_key=True, index=True),
    Column("role", Text, nullable=False),
    _time("joined_at", default=True),
)

invitations = Table(
    "invitations",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("company_id", ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
    Column("email", Text, nullable=False),
    Column("role", Text, nullable=False),
    Column("token_hash", LargeBinary, nullable=False, unique=True),
    _time("created_at", default=True),
    _time("expires_at"),
)
projects = Table(
    "projects",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("company_id", ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
    Column("name", Text, nullable=False),
    Column("customer", Text, nullable=False),
    Column("description", Text, nullable=False),
    _time("created_at", default=True),
)
designs = Table(
    "designs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("company_id", ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
    Column("project_id", ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
    Column("status", Text, nullable=False),
    _time("created_at", default=True),
)
# JSON, not JSONB: the settings come back exactly as they were saved.
design_versions = Table(
    "design_versions",
    metadata,
    Column("design_id", ForeignKey("designs.id", ondelete="CASCADE"), primary_key=True),
    Column("number", Integer, primary_key=True),
    Column("company_id", Uuid, nullable=False),
    _time("saved_at", default=True),
    Column("author_id", ForeignKey("users.id"), nullable=False),
    Column("settings", JSON, nullable=False),
    Column("motif", LargeBinary),
)
reviews = Table(
    "reviews",
    metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("company_id", Uuid, nullable=False),
    Column("design_id", ForeignKey("designs.id", ondelete="CASCADE"), nullable=False),
    Column("version", Integer, nullable=False),
    Column("status", Text, nullable=False),
    Column("note", Text, nullable=False),
    Column("author_id", ForeignKey("users.id"), nullable=False),
    _time("at", default=True),
)

audit_logs = Table(
    "audit_logs",
    metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("company_id", ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
    _time("at", default=True),
    Column("actor_id", ForeignKey("users.id"), nullable=False),
    Column("kind", Text, nullable=False),
    Column("target", Text, nullable=False),
    Column("role", Text),
)
machines = Table(
    "machines",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("company_id", ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
    Column("name", Text, nullable=False),
    Column("manufacturer", Text, nullable=False),
    Column("model", Text, nullable=False),
    Column("gauge", Text, nullable=False),
    Column("needles", Integer),
    Column("yarn_carriers", Integer),
    _time("created_at", default=True),
)

# The files of these photos are kept by `storage`.
assets = Table(
    "assets",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("company_id", Uuid, nullable=False),
    Column("design_id", ForeignKey("designs.id", ondelete="CASCADE"), nullable=False),
    Column("view", Text, nullable=False),
    Column("width", Integer, nullable=False),
    Column("height", Integer, nullable=False),
    Column("sha256", Text, nullable=False),
    _time("created_at", default=True),
)

# Never the description itself.
ai_requests = Table(
    "ai_requests",
    metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("company_id", ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", ForeignKey("users.id"), nullable=False),
    _time("at", default=True),
    Column("prompt_version", Text, nullable=False),
    Column("result", Text, nullable=False),
    Column("model", Text),
    Column("input_tokens", Integer),
    Column("output_tokens", Integer),
)


@cache
def _engine() -> Engine:
    return create_engine(
        settings().database_url.get_secret_value(), hide_parameters=True, pool_pre_ping=True
    )


@contextmanager
def transaction(
    *, user_id: UUID | str | None = None, company_id: UUID | str | None = None
) -> Iterator[Connection]:
    """One transaction that sees the rows of this user and company. An error undoes it."""
    with _engine().begin() as connection:
        connection.execute(
            select(
                func.set_config("app.user_id", str(user_id or ""), True),
                func.set_config("app.company_id", str(company_id or ""), True),
            )
        )
        yield connection
