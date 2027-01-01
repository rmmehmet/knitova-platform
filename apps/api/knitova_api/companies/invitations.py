"""Bring people into a company with a link that the inviting person passes on."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import delete, func, insert, select
from sqlalchemy.dialects.postgresql import insert as insert_if_new

from knitova_api.accounts.security import SignedIn, fingerprint
from knitova_api.companies.access import as_member
from knitova_api.companies.activity import Kind, record
from knitova_api.companies.permissions import Permission, Role
from knitova_api.companies.routes import Company
from knitova_api.database import companies, invitations, memberships, transaction, users
from knitova_api.errors import ApiError
from knitova_api.fields import Address

router = APIRouter(prefix="/api/v1", tags=["invitations"])

LENGTH = timedelta(days=7)


class NewInvitation(BaseModel):
    email: Address
    role: Role


class Invitation(NewInvitation):
    id: UUID
    expires_at: datetime


class CreatedInvitation(Invitation):
    """The only answer that contains the secret of the link. It is not stored."""

    token: str


class Link(BaseModel):
    token: str


@router.get("/companies/{company_id}/invitations")
def list_open(company_id: UUID, user_id: SignedIn) -> list[Invitation]:
    with as_member(user_id, company_id, Permission.MANAGE_MEMBERS) as (connection, _):
        rows = connection.execute(
            select(invitations)
            .where(invitations.c.company_id == company_id, invitations.c.expires_at > func.now())
            .order_by(invitations.c.created_at)
        ).all()
    return [Invitation.model_validate(row, from_attributes=True) for row in rows]


@router.post("/companies/{company_id}/invitations", status_code=201)
def invite(company_id: UUID, body: NewInvitation, user_id: SignedIn) -> CreatedInvitation:
    """A new invitation for the same address replaces the earlier one."""
    token = secrets.token_urlsafe(32)
    created = CreatedInvitation(
        id=uuid4(),
        email=body.email,
        role=body.role,
        expires_at=datetime.now(UTC) + LENGTH,
        token=token,
    )
    with as_member(user_id, company_id, Permission.MANAGE_MEMBERS) as (connection, actor):
        earlier = connection.execute(
            delete(invitations)
            .where(invitations.c.company_id == company_id, invitations.c.email == body.email)
            .returning(invitations.c.role)
        ).scalar_one_or_none()
        _only_owners_handle_owners(actor, body.role, earlier)
        member = select(memberships.c.user_id).join(users, users.c.id == memberships.c.user_id)
        member = member.where(memberships.c.company_id == company_id, users.c.email == body.email)
        if connection.execute(member).one_or_none():
            raise ApiError(409, "already_member")
        connection.execute(
            insert(invitations).values(
                company_id=company_id,
                token_hash=fingerprint(token),
                **created.model_dump(exclude={"token"}),
            )
        )
        record(connection, company_id, user_id, Kind.MEMBER_INVITED, body.email, body.role)
    return created


@router.delete("/companies/{company_id}/invitations/{invitation_id}", status_code=204)
def cancel(company_id: UUID, invitation_id: UUID, user_id: SignedIn) -> None:
    with as_member(user_id, company_id, Permission.MANAGE_MEMBERS) as (connection, actor):
        cancelled = connection.execute(
            delete(invitations)
            .where(invitations.c.company_id == company_id, invitations.c.id == invitation_id)
            .returning(invitations.c.role, invitations.c.email)
        ).one_or_none()
        if cancelled is None:
            raise ApiError(404, "not_found")
        _only_owners_handle_owners(actor, cancelled.role)
        record(connection, company_id, user_id, Kind.INVITATION_CANCELLED, cancelled.email)


@router.post("/invitations/accept")
def accept(body: Link, user_id: SignedIn) -> Company:
    """Join the company. The link works once, and only for the invited address."""
    token_hash = fingerprint(body.token)
    with transaction(user_id=user_id) as connection:
        connection.execute(select(func.set_config("app.invitation", token_hash.hex(), True)))
        invitation = connection.execute(
            select(invitations).where(
                invitations.c.token_hash == token_hash, invitations.c.expires_at > func.now()
            )
        ).one_or_none()
        if invitation is None:
            raise ApiError(400, "link_invalid")
        person = connection.execute(select(users).where(users.c.id == user_id)).one()
        if person.email != invitation.email:
            raise ApiError(403, "other_address")

        company_id = invitation.company_id
        connection.execute(select(func.set_config("app.company_id", str(company_id), True)))
        connection.execute(
            select(companies.c.id).where(companies.c.id == company_id).with_for_update()
        )
        used = connection.execute(
            delete(invitations).where(invitations.c.id == invitation.id)
        ).rowcount
        if not used:  # Cancelled or used while this request was waiting.
            raise ApiError(400, "link_invalid")
        joined = connection.execute(
            insert_if_new(memberships)
            .values(company_id=company_id, user_id=user_id, role=invitation.role)
            .on_conflict_do_nothing()
        ).rowcount
        if joined:
            role = Role(invitation.role)
            record(connection, company_id, user_id, Kind.MEMBER_JOINED, person.name, role)
        row = connection.execute(
            select(companies, memberships.c.role)
            .join(memberships, memberships.c.company_id == companies.c.id)
            .where(companies.c.id == company_id, memberships.c.user_id == user_id)
        ).one()
    return Company.model_validate(row, from_attributes=True)


def _only_owners_handle_owners(actor: Role, *roles: str | None) -> None:
    """An error here also undoes what the request has already changed."""
    if actor is not Role.OWNER and Role.OWNER in roles:
        raise ApiError(403, "forbidden")
