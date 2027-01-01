"""Who did what in a company. Written together with the change itself."""

from datetime import datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import insert, select
from sqlalchemy.engine import Connection

from knitova_api.accounts.security import SignedIn
from knitova_api.companies.access import as_member
from knitova_api.companies.permissions import ALLOWED, Permission, Role
from knitova_api.database import audit_logs, users

router = APIRouter(prefix="/api/v1/companies/{company_id}/activity", tags=["activity"])

PAGE = 50


class Kind(StrEnum):
    COMPANY_CREATED = "company_created"
    COMPANY_UPDATED = "company_updated"
    PROJECT_CREATED = "project_created"
    PROJECT_UPDATED = "project_updated"
    PROJECT_DELETED = "project_deleted"
    DESIGN_CREATED = "design_created"
    DESIGN_SAVED = "design_saved"
    DESIGN_SENT = "design_sent"
    DESIGN_APPROVED = "design_approved"
    DESIGN_RETURNED = "design_returned"
    DESIGN_DELETED = "design_deleted"
    PACKAGE_DOWNLOADED = "package_downloaded"
    MACHINE_TRIAL_DOWNLOADED = "machine_trial_downloaded"
    PHOTO_ADDED = "photo_added"
    PHOTO_REMOVED = "photo_removed"
    MACHINE_ADDED = "machine_added"
    MACHINE_UPDATED = "machine_updated"
    MACHINE_REMOVED = "machine_removed"
    MEMBER_INVITED = "member_invited"
    INVITATION_CANCELLED = "invitation_cancelled"
    MEMBER_JOINED = "member_joined"
    ROLE_CHANGED = "role_changed"
    MEMBER_REMOVED = "member_removed"


# Only people who manage members see these.
ABOUT_PEOPLE = (
    Kind.MEMBER_INVITED,
    Kind.INVITATION_CANCELLED,
    Kind.MEMBER_JOINED,
    Kind.ROLE_CHANGED,
    Kind.MEMBER_REMOVED,
)


class Entry(BaseModel):
    """`role` is the role that a person was given."""

    id: int
    at: datetime
    actor: str
    kind: Kind
    target: str
    role: Role | None


class Page(BaseModel):
    """Newest first. `next` is the `before` of the following page."""

    entries: list[Entry]
    next: int | None


def record(
    connection: Connection,
    company_id: UUID,
    actor_id: UUID,
    kind: Kind,
    target: str,
    role: Role | None = None,
) -> None:
    """Call this in the transaction of the change, so that neither exists without the other."""
    connection.execute(
        insert(audit_logs).values(
            company_id=company_id,
            actor_id=actor_id,
            kind=kind.value,
            target=target,
            role=role.value if role else None,
        )
    )


@router.get("")
def list_page(
    company_id: UUID, user_id: SignedIn, before: Annotated[int | None, Query(ge=1, lt=2**63)] = None
) -> Page:
    with as_member(user_id, company_id) as (connection, role):
        query = (
            select(audit_logs, users.c.name.label("actor"))
            .join(users, users.c.id == audit_logs.c.actor_id)
            .where(audit_logs.c.company_id == company_id)
            .order_by(audit_logs.c.id.desc())
            .limit(PAGE + 1)
        )
        if role not in ALLOWED[Permission.MANAGE_MEMBERS]:
            query = query.where(audit_logs.c.kind.not_in(ABOUT_PEOPLE))
        if before is not None:
            query = query.where(audit_logs.c.id < before)
        rows = connection.execute(query).all()
    entries = [Entry.model_validate(row, from_attributes=True) for row in rows[:PAGE]]
    return Page(entries=entries, next=entries[-1].id if len(rows) > PAGE else None)
