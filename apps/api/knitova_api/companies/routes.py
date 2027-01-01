import re
import secrets
import unicodedata
from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import delete, insert, select, update
from sqlalchemy.engine import Connection
from sqlalchemy.exc import IntegrityError

from knitova_api.accounts.security import SignedIn
from knitova_api.companies.access import as_member
from knitova_api.companies.activity import Kind, record
from knitova_api.companies.permissions import Permission, Role
from knitova_api.database import companies, memberships, transaction, users
from knitova_api.errors import ApiError
from knitova_api.fields import Name

router = APIRouter(prefix="/api/v1/companies", tags=["companies"])


class CompanyDetails(BaseModel):
    name: Name
    country: Name


class Company(CompanyDetails):
    id: UUID
    slug: str
    role: Role


class Member(BaseModel):
    user_id: UUID
    name: str
    email: str
    role: Role
    joined_at: datetime


class RoleChange(BaseModel):
    role: Role


def slug_for(name: str) -> str:
    plain = unicodedata.normalize("NFD", name.replace("ı", "i").lower())
    plain = "".join(letter for letter in plain if not unicodedata.combining(letter))
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:60] or "company"


@router.get("")
def list_own(user_id: SignedIn) -> list[Company]:
    with transaction(user_id=user_id) as connection:
        rows = connection.execute(
            select(companies, memberships.c.role)
            .join(memberships, memberships.c.company_id == companies.c.id)
            .where(memberships.c.user_id == user_id)
            .order_by(companies.c.created_at)
        ).all()
    return [Company.model_validate(row, from_attributes=True) for row in rows]


@router.post("", status_code=201)
def create(body: CompanyDetails, user_id: SignedIn) -> Company:
    slug = slug_for(body.name)
    while True:
        company_id = uuid4()
        try:
            with transaction(user_id=user_id, company_id=company_id) as connection:
                connection.execute(
                    insert(companies).values(id=company_id, slug=slug, **body.model_dump())
                )
                connection.execute(
                    insert(memberships).values(
                        company_id=company_id, user_id=user_id, role=Role.OWNER.value
                    )
                )
                record(connection, company_id, user_id, Kind.COMPANY_CREATED, body.name)
        except IntegrityError as error:
            if "companies_slug_key" not in str(error.orig):
                raise
            slug = f"{slug_for(body.name)}-{secrets.token_hex(3)}"
        else:
            return Company(id=company_id, slug=slug, role=Role.OWNER, **body.model_dump())


@router.patch("/{company_id}")
def change(company_id: UUID, body: CompanyDetails, user_id: SignedIn) -> Company:
    with as_member(user_id, company_id, Permission.MANAGE_COMPANY) as (connection, role):
        slug = connection.execute(
            update(companies)
            .where(companies.c.id == company_id)
            .values(body.model_dump())
            .returning(companies.c.slug)
        ).scalar_one()
        record(connection, company_id, user_id, Kind.COMPANY_UPDATED, body.name)
    return Company(id=company_id, slug=slug, role=role, **body.model_dump())


@router.get("/{company_id}/members")
def list_members(company_id: UUID, user_id: SignedIn) -> list[Member]:
    with as_member(user_id, company_id) as (connection, _):
        rows = connection.execute(
            select(memberships, users.c.name, users.c.email)
            .join(users, users.c.id == memberships.c.user_id)
            .where(memberships.c.company_id == company_id)
            .order_by(memberships.c.joined_at)
        ).all()
    return [Member.model_validate(row, from_attributes=True) for row in rows]


@router.patch("/{company_id}/members/{member_id}", status_code=204)
def change_role(company_id: UUID, member_id: UUID, body: RoleChange, user_id: SignedIn) -> None:
    with as_member(user_id, company_id, Permission.MANAGE_MEMBERS) as (connection, role):
        if body.role is Role.OWNER and role is not Role.OWNER:
            raise ApiError(403, "forbidden")
        if _check_may_lose_role(connection, company_id, member_id, role, body.role) is body.role:
            return
        connection.execute(
            update(memberships)
            .where(memberships.c.company_id == company_id, memberships.c.user_id == member_id)
            .values(role=body.role.value)
        )
        name = _name(connection, member_id)
        record(connection, company_id, user_id, Kind.ROLE_CHANGED, name, body.role)


@router.delete("/{company_id}/members/{member_id}", status_code=204)
def remove_member(company_id: UUID, member_id: UUID, user_id: SignedIn) -> None:
    with as_member(user_id, company_id, Permission.MANAGE_MEMBERS) as (connection, role):
        _check_may_lose_role(connection, company_id, member_id, role, None)
        connection.execute(
            delete(memberships).where(
                memberships.c.company_id == company_id, memberships.c.user_id == member_id
            )
        )
        record(connection, company_id, user_id, Kind.MEMBER_REMOVED, _name(connection, member_id))


def _check_may_lose_role(
    connection: Connection, company_id: UUID, member_id: UUID, actor: Role, new: Role | None
) -> Role:
    """Only owners change owners, and the last owner always stays. Returns the present role."""
    roles = {
        row.user_id: Role(row.role)
        for row in connection.execute(
            select(memberships).where(memberships.c.company_id == company_id)
        )
    }
    if member_id not in roles:
        raise ApiError(404, "not_found")
    if roles[member_id] is not Role.OWNER or new is Role.OWNER:
        return roles[member_id]
    if actor is not Role.OWNER:
        raise ApiError(403, "forbidden")
    if list(roles.values()).count(Role.OWNER) == 1:
        raise ApiError(409, "last_owner")
    return roles[member_id]


def _name(connection: Connection, member_id: UUID) -> str:
    name: str = connection.execute(select(users.c.name).where(users.c.id == member_id)).scalar_one()
    return name
