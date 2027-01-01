"""What the admin panel shows about all companies. It changes nothing.

The rows come from database functions that check the admin again and leave out the work of the
companies: no designs, photos or notes, and no names of designs and projects.
"""

from datetime import datetime
from itertools import groupby
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import func, select

from knitova_api.companies.activity import Kind
from knitova_api.companies.permissions import Role
from knitova_api.database import transaction
from knitova_api.platform.access import PlatformAdmin

router = APIRouter(prefix="/api/v1/platform", tags=["platform"])

PAGE = 50

Before = Annotated[int | None, Query(ge=1, lt=2**63)]


class CompanySummary(BaseModel):
    id: UUID
    name: str
    country: str
    created_at: datetime
    members: int
    projects: int
    designs: int
    versions: int


class PersonCompany(BaseModel):
    id: UUID
    name: str
    role: Role


class PersonSummary(BaseModel):
    id: UUID
    name: str
    email: str
    confirmed: bool
    platform_admin: bool
    created_at: datetime
    companies: list[PersonCompany]


class PlatformEntry(BaseModel):
    """Without the name of what was changed."""

    id: int
    at: datetime
    company: str
    actor: str
    kind: Kind


class LoginEntry(BaseModel):
    """`name` and `email` are empty when the address had no account."""

    id: int
    at: datetime
    name: str | None
    email: str | None
    worked: bool


class ActivityPage(BaseModel):
    """Newest first. `next` is the `before` of the following page."""

    entries: list[PlatformEntry]
    next: int | None


class LoginPage(BaseModel):
    entries: list[LoginEntry]
    next: int | None


@router.get("/companies")
def companies(admin_id: PlatformAdmin) -> list[CompanySummary]:
    rows = func.platform_companies().table_valued(*CompanySummary.model_fields)
    with transaction(user_id=admin_id) as connection:
        found = connection.execute(select(rows)).all()
    return [CompanySummary.model_validate(row, from_attributes=True) for row in found]


@router.get("/people")
def people(admin_id: PlatformAdmin) -> list[PersonSummary]:
    own = [name for name in PersonSummary.model_fields if name != "companies"]
    rows = func.platform_people().table_valued(*own, "company_id", "company", "role")
    with transaction(user_id=admin_id) as connection:
        found = connection.execute(select(rows)).mappings().all()
    result = []
    for _, group in groupby(found, key=lambda row: row["id"]):
        memberships = list(group)
        joined = [
            PersonCompany(id=row["company_id"], name=row["company"], role=row["role"])
            for row in memberships
            if row["company_id"]
        ]
        result.append(
            PersonSummary(**{name: memberships[0][name] for name in own}, companies=joined)
        )
    return result


@router.get("/activity")
def activity(admin_id: PlatformAdmin, before: Before = None) -> ActivityPage:
    rows = func.platform_activity(before, PAGE + 1).table_valued(*PlatformEntry.model_fields)
    with transaction(user_id=admin_id) as connection:
        found = connection.execute(select(rows)).all()
    entries = [PlatformEntry.model_validate(row, from_attributes=True) for row in found[:PAGE]]
    return ActivityPage(entries=entries, next=entries[-1].id if len(found) > PAGE else None)


@router.get("/logins")
def logins(admin_id: PlatformAdmin, before: Before = None) -> LoginPage:
    rows = func.platform_logins(before, PAGE + 1).table_valued(*LoginEntry.model_fields)
    with transaction(user_id=admin_id) as connection:
        found = connection.execute(select(rows)).all()
    entries = [LoginEntry.model_validate(row, from_attributes=True) for row in found[:PAGE]]
    return LoginPage(entries=entries, next=entries[-1].id if len(found) > PAGE else None)
