"""The only way into the data of a company."""

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.engine import Connection

from knitova_api.companies.permissions import ALLOWED, Permission, Role
from knitova_api.database import companies, memberships, transaction
from knitova_api.errors import ApiError


@contextmanager
def as_member(
    user_id: UUID, company_id: UUID, permission: Permission | None = None
) -> Iterator[tuple[Connection, Role]]:
    """A transaction inside one company, after checking membership and role.

    Changes lock the company, so that they run one after another.
    """
    with transaction(user_id=user_id) as connection:
        own = select(memberships.c.role).where(
            memberships.c.user_id == user_id, memberships.c.company_id == company_id
        )
        if connection.execute(own).one_or_none() is None:
            raise ApiError(404, "not_found")
        connection.execute(select(func.set_config("app.company_id", str(company_id), True)))
        if permission:
            connection.execute(
                select(companies.c.id).where(companies.c.id == company_id).with_for_update()
            )
        # Read again: an earlier change may have removed this member while we waited.
        role = connection.execute(own).scalar_one_or_none()
        if role is None:
            raise ApiError(404, "not_found")
        if permission and role not in ALLOWED[permission]:
            raise ApiError(403, "forbidden")
        yield connection, Role(role)
