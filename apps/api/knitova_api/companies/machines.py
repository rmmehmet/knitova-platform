"""The machines of a company, as its people describe them. Nothing here is verified."""

from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import delete, insert, select, update

from knitova_api.accounts.security import SignedIn
from knitova_api.companies.access import as_member
from knitova_api.companies.activity import Kind, record
from knitova_api.companies.permissions import Permission
from knitova_api.database import machines
from knitova_api.errors import ApiError
from knitova_api.fields import Name, OptionalName

router = APIRouter(prefix="/api/v1/companies/{company_id}/machines", tags=["machines"])


# The Knit Engine has the same limit. It only catches typing errors.
_Count = Annotated[int, Field(ge=1, le=5000)]


class MachineDetails(BaseModel):
    """`needles` counts the needles of one bed that one piece of fabric can use."""

    name: Name
    manufacturer: Name
    model: OptionalName = ""
    gauge: OptionalName = ""
    needles: _Count | None = None
    yarn_carriers: _Count | None = None


class Machine(MachineDetails):
    id: UUID


@router.get("")
def list_all(company_id: UUID, user_id: SignedIn) -> list[Machine]:
    with as_member(user_id, company_id) as (connection, _):
        rows = connection.execute(
            select(machines)
            .where(machines.c.company_id == company_id)
            .order_by(machines.c.created_at)
        ).all()
    return [Machine.model_validate(row, from_attributes=True) for row in rows]


@router.post("", status_code=201)
def add(company_id: UUID, body: MachineDetails, user_id: SignedIn) -> Machine:
    machine = Machine(id=uuid4(), **body.model_dump())
    with as_member(user_id, company_id, Permission.MANAGE_MACHINES) as (connection, _):
        connection.execute(insert(machines).values(company_id=company_id, **machine.model_dump()))
        record(connection, company_id, user_id, Kind.MACHINE_ADDED, body.name)
    return machine


@router.patch("/{machine_id}")
def change(company_id: UUID, machine_id: UUID, body: MachineDetails, user_id: SignedIn) -> Machine:
    with as_member(user_id, company_id, Permission.MANAGE_MACHINES) as (connection, _):
        changed = connection.execute(
            update(machines)
            .where(machines.c.company_id == company_id, machines.c.id == machine_id)
            .values(body.model_dump())
        ).rowcount
        if not changed:
            raise ApiError(404, "not_found")
        record(connection, company_id, user_id, Kind.MACHINE_UPDATED, body.name)
    return Machine(id=machine_id, **body.model_dump())


@router.delete("/{machine_id}", status_code=204)
def remove(company_id: UUID, machine_id: UUID, user_id: SignedIn) -> None:
    with as_member(user_id, company_id, Permission.MANAGE_MACHINES) as (connection, _):
        name = connection.execute(
            delete(machines)
            .where(machines.c.company_id == company_id, machines.c.id == machine_id)
            .returning(machines.c.name)
        ).scalar_one_or_none()
        if name is None:
            raise ApiError(404, "not_found")
        record(connection, company_id, user_id, Kind.MACHINE_REMOVED, name)
