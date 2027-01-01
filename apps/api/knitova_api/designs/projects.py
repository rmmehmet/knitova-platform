from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import delete, insert, select, update

from knitova_api.accounts.security import SignedIn
from knitova_api.companies.access import as_member
from knitova_api.companies.activity import Kind, record
from knitova_api.companies.permissions import Permission
from knitova_api.database import projects
from knitova_api.designs.photos import photos_of, remove_files
from knitova_api.errors import ApiError
from knitova_api.fields import Name, OptionalText

router = APIRouter(prefix="/api/v1/companies/{company_id}/projects", tags=["projects"])


class ProjectDetails(BaseModel):
    name: Name
    customer: OptionalText = ""
    description: OptionalText = ""


class Project(ProjectDetails):
    id: UUID
    created_at: datetime


@router.get("")
def list_all(company_id: UUID, user_id: SignedIn) -> list[Project]:
    with as_member(user_id, company_id) as (connection, _):
        rows = connection.execute(
            select(projects)
            .where(projects.c.company_id == company_id)
            .order_by(projects.c.created_at.desc())
        ).all()
    return [Project.model_validate(row, from_attributes=True) for row in rows]


@router.post("", status_code=201)
def create(company_id: UUID, body: ProjectDetails, user_id: SignedIn) -> Project:
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        row = connection.execute(
            insert(projects)
            .values(id=uuid4(), company_id=company_id, **body.model_dump())
            .returning(projects)
        ).one()
        record(connection, company_id, user_id, Kind.PROJECT_CREATED, body.name)
    return Project.model_validate(row, from_attributes=True)


@router.patch("/{project_id}")
def change(company_id: UUID, project_id: UUID, body: ProjectDetails, user_id: SignedIn) -> Project:
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        row = connection.execute(
            update(projects)
            .where(projects.c.company_id == company_id, projects.c.id == project_id)
            .values(body.model_dump())
            .returning(projects)
        ).one_or_none()
        if row is None:
            raise ApiError(404, "not_found")
        record(connection, company_id, user_id, Kind.PROJECT_UPDATED, body.name)
    return Project.model_validate(row, from_attributes=True)


@router.delete("/{project_id}", status_code=204)
def remove(company_id: UUID, project_id: UUID, user_id: SignedIn) -> None:
    """Remove the project with all its designs."""
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        photos = photos_of(connection, company_id, project_id=project_id)
        name = connection.execute(
            delete(projects)
            .where(projects.c.company_id == company_id, projects.c.id == project_id)
            .returning(projects.c.name)
        ).scalar_one_or_none()
        if name is None:
            raise ApiError(404, "not_found")
        record(connection, company_id, user_id, Kind.PROJECT_DELETED, name)
    remove_files(company_id, photos)
