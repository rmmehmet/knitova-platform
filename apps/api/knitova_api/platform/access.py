"""Platform admins are apart from the roles in a company."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends
from sqlalchemy import exists, select
from sqlalchemy.engine import Connection

from knitova_api.accounts.security import SignedIn
from knitova_api.database import platform_admins, transaction
from knitova_api.errors import ApiError


def is_platform_admin(connection: Connection, user_id: UUID) -> bool:
    return bool(
        connection.execute(
            select(exists().where(platform_admins.c.user_id == user_id))
        ).scalar_one()
    )


def _platform_admin(user_id: SignedIn) -> UUID:
    """For other people the panel does not exist."""
    with transaction() as connection:
        if not is_platform_admin(connection, user_id):
            raise ApiError(404, "not_found")
    return user_id


PlatformAdmin = Annotated[UUID, Depends(_platform_admin)]
