"""Designs and their versions. A saved version never changes."""

import base64
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel
from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.engine import Connection

from handoff.texts import Language
from knitova_api.accounts.security import SignedIn
from knitova_api.calculation import (
    DesignInput,
    DesignPreview,
    calculate_preview,
    check,
    zip_machine_trial,
    zip_package,
)
from knitova_api.companies.access import as_member
from knitova_api.companies.activity import Kind, record
from knitova_api.companies.permissions import Permission
from knitova_api.database import design_versions, designs, projects, reviews, users
from knitova_api.designs.photos import photos_of, remove_files
from knitova_api.errors import ApiError
from knitova_api.fields import OptionalText

_MachineValue = Annotated[int, Query(ge=1, le=999)]

router = APIRouter(prefix="/api/v1/companies/{company_id}/designs", tags=["designs"])


class Status(StrEnum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"


_KINDS = {
    Status.DRAFT: Kind.DESIGN_RETURNED,
    Status.IN_REVIEW: Kind.DESIGN_SENT,
    Status.APPROVED: Kind.DESIGN_APPROVED,
}


class NewDesign(DesignInput):
    project_id: UUID


class NewVersion(DesignInput):
    """`parent` is the version that the changes started from."""

    parent: int


class StatusChange(BaseModel):
    """`version` is the newest version that the person has seen. A return needs a note."""

    status: Status
    version: int
    note: OptionalText = ""


class DesignSummary(BaseModel):
    id: UUID
    project_id: UUID
    status: Status
    title: str
    color: str | None
    version: int
    saved_at: datetime


class VersionInfo(BaseModel):
    number: int
    saved_at: datetime
    author: str


class Version(VersionInfo):
    settings: dict[str, Any]
    motif_base64: str | None


class Review(BaseModel):
    """One step: sent to review, approved, or returned to draft."""

    status: Status
    version: int
    note: str
    author: str
    at: datetime


class Design(BaseModel):
    """Versions and reviews are listed newest first."""

    id: UUID
    project_id: UUID
    status: Status
    versions: list[VersionInfo]
    latest: Version
    reviews: list[Review]


@router.get("")
def list_all(company_id: UUID, user_id: SignedIn) -> list[DesignSummary]:
    newest = (
        select(
            design_versions.c.design_id,
            design_versions.c.number,
            design_versions.c.saved_at,
            design_versions.c.settings,
        )
        .where(design_versions.c.company_id == company_id)
        .ext(distinct_on(design_versions.c.design_id))
        .order_by(design_versions.c.design_id, design_versions.c.number.desc())
        .subquery()
    )
    with as_member(user_id, company_id) as (connection, _):
        rows = connection.execute(
            select(designs, newest.c.number, newest.c.saved_at, newest.c.settings)
            .join(newest, newest.c.design_id == designs.c.id)
            .where(designs.c.company_id == company_id)
            .order_by(newest.c.saved_at.desc())
        ).all()
    return [
        DesignSummary(
            id=row.id,
            project_id=row.project_id,
            status=row.status,
            title=row.settings["title"],
            color=next((color["display_hex"] for color in row.settings.get("colors", ())), None),
            version=row.number,
            saved_at=row.saved_at,
        )
        for row in rows
    ]


@router.post("", status_code=201)
def create(company_id: UUID, body: NewDesign, user_id: SignedIn) -> Design:
    motif = _check(company_id, body, user_id)
    design_id = uuid4()
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        project = select(projects.c.id).where(
            projects.c.company_id == company_id, projects.c.id == body.project_id
        )
        if connection.execute(project).one_or_none() is None:
            raise ApiError(404, "not_found")
        connection.execute(
            insert(designs).values(
                id=design_id,
                company_id=company_id,
                project_id=body.project_id,
                status=Status.DRAFT.value,
            )
        )
        _add_version(connection, company_id, design_id, 1, user_id, body, motif)
        record(connection, company_id, user_id, Kind.DESIGN_CREATED, body.settings["title"])
        return _read(connection, company_id, design_id)


@router.post("/preview")
def preview(company_id: UUID, body: DesignInput, user_id: SignedIn) -> DesignPreview:
    """Calculate without saving."""
    with as_member(user_id, company_id):
        pass
    return calculate_preview(body)


@router.get("/{design_id}")
def read(company_id: UUID, design_id: UUID, user_id: SignedIn) -> Design:
    with as_member(user_id, company_id) as (connection, _):
        return _read(connection, company_id, design_id)


@router.patch("/{design_id}")
def change_status(
    company_id: UUID, design_id: UUID, body: StatusChange, user_id: SignedIn
) -> Design:
    """Send a draft to review, or approve or return a design that is in review."""
    sending = body.status is Status.IN_REVIEW
    needed = Permission.EDIT_DESIGNS if sending else Permission.REVIEW_DESIGNS
    with as_member(user_id, company_id, needed) as (connection, _):
        design = _read(connection, company_id, design_id)
        if design.latest.number != body.version:
            raise ApiError(409, "version_conflict")
        if design.status is not (Status.DRAFT if sending else Status.IN_REVIEW):
            raise ApiError(409, "status_changed")
        if body.status is Status.DRAFT and not body.note:
            raise ApiError(422, "note_needed")
        _set_status(connection, company_id, design_id, body.status)
        connection.execute(
            insert(reviews).values(
                company_id=company_id,
                design_id=design_id,
                version=body.version,
                status=body.status.value,
                note=body.note,
                author_id=user_id,
            )
        )
        title = design.latest.settings["title"]
        record(connection, company_id, user_id, _KINDS[body.status], title)
        return _read(connection, company_id, design_id)


@router.delete("/{design_id}", status_code=204)
def remove(company_id: UUID, design_id: UUID, user_id: SignedIn) -> None:
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        title = _read(connection, company_id, design_id).latest.settings["title"]
        photos = photos_of(connection, company_id, design_id=design_id)
        connection.execute(
            delete(designs).where(designs.c.company_id == company_id, designs.c.id == design_id)
        )
        record(connection, company_id, user_id, Kind.DESIGN_DELETED, title)
    remove_files(company_id, photos)


@router.post("/{design_id}/versions", status_code=201)
def save(company_id: UUID, design_id: UUID, body: NewVersion, user_id: SignedIn) -> Design:
    """Save a new version. A reviewed or approved design becomes a draft again."""
    motif = _check(company_id, body, user_id)
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        # Changes inside one company wait for each other, so this number stays the newest.
        newest = connection.execute(
            select(func.max(design_versions.c.number)).where(
                design_versions.c.company_id == company_id,
                design_versions.c.design_id == design_id,
            )
        ).scalar_one()
        if newest is None:
            raise ApiError(404, "not_found")
        if newest != body.parent:
            raise ApiError(409, "version_conflict")
        _add_version(connection, company_id, design_id, newest + 1, user_id, body, motif)
        _set_status(connection, company_id, design_id, Status.DRAFT)
        record(connection, company_id, user_id, Kind.DESIGN_SAVED, body.settings["title"])
        return _read(connection, company_id, design_id)


@router.get("/{design_id}/versions/{number}")
def read_version(company_id: UUID, design_id: UUID, number: int, user_id: SignedIn) -> Version:
    with as_member(user_id, company_id) as (connection, _):
        return _version(connection, company_id, design_id, number)


@router.get("/{design_id}/versions/{number}/package", response_class=Response)
def package(
    company_id: UUID,
    design_id: UUID,
    number: int,
    user_id: SignedIn,
    language: Language = Language.EN,
) -> Response:
    """The handoff package of a saved version as one zip file."""
    with as_member(user_id, company_id, Permission.EXPORT_DESIGNS) as (connection, _):
        version = _version(connection, company_id, design_id, number)
    data = zip_package(
        DesignInput(settings=version.settings, motif_base64=version.motif_base64, language=language)
    )
    with as_member(user_id, company_id, Permission.EXPORT_DESIGNS) as (connection, _):
        record(connection, company_id, user_id, Kind.PACKAGE_DOWNLOADED, version.settings["title"])
    return Response(
        data,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="knitova-package.zip"'},
    )


@router.get("/{design_id}/versions/{number}/machine-trial", response_class=Response)
def machine_trial(
    company_id: UUID,
    design_id: UUID,
    number: int,
    user_id: SignedIn,
    gauge: _MachineValue,
    carrier: _MachineValue,
    speed: _MachineValue,
    stitch_length: _MachineValue,
    language: Language = Language.EN,
) -> Response:
    """Untested machine files of a saved version as one zip file. Not a machine program."""
    with as_member(user_id, company_id, Permission.EXPORT_DESIGNS) as (connection, _):
        version = _version(connection, company_id, design_id, number)
    data = zip_machine_trial(
        DesignInput(
            settings=version.settings, motif_base64=version.motif_base64, language=language
        ),
        gauge=gauge,
        carrier=carrier,
        speed=speed,
        stitch_length=stitch_length,
    )
    title = version.settings["title"]
    with as_member(user_id, company_id, Permission.EXPORT_DESIGNS) as (connection, _):
        record(connection, company_id, user_id, Kind.MACHINE_TRIAL_DOWNLOADED, title)
    return Response(
        data,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="knitova-machine-trial.zip"'},
    )


def _check(company_id: UUID, body: DesignInput, user_id: UUID) -> bytes | None:
    """Calculate before the company is locked, but only for people who may save."""
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS):
        pass
    return check(body)


def _add_version(
    connection: Connection,
    company_id: UUID,
    design_id: UUID,
    number: int,
    author_id: UUID,
    body: DesignInput,
    motif: bytes | None,
) -> None:
    connection.execute(
        insert(design_versions).values(
            company_id=company_id,
            design_id=design_id,
            number=number,
            author_id=author_id,
            settings=body.settings,
            motif=motif,
        )
    )


def _set_status(connection: Connection, company_id: UUID, design_id: UUID, status: Status) -> None:
    connection.execute(
        update(designs)
        .where(designs.c.company_id == company_id, designs.c.id == design_id)
        .values(status=status.value)
    )


def _read(connection: Connection, company_id: UUID, design_id: UUID) -> Design:
    design = connection.execute(
        select(designs).where(designs.c.company_id == company_id, designs.c.id == design_id)
    ).one_or_none()
    if design is None:
        raise ApiError(404, "not_found")
    rows = connection.execute(
        select(design_versions.c.number, design_versions.c.saved_at, users.c.name.label("author"))
        .join(users, users.c.id == design_versions.c.author_id)
        .where(design_versions.c.company_id == company_id, design_versions.c.design_id == design_id)
        .order_by(design_versions.c.number.desc())
    ).all()
    steps = connection.execute(
        select(reviews, users.c.name.label("author"))
        .join(users, users.c.id == reviews.c.author_id)
        .where(reviews.c.company_id == company_id, reviews.c.design_id == design_id)
        .order_by(reviews.c.id.desc())
    ).all()
    versions = [VersionInfo.model_validate(row, from_attributes=True) for row in rows]
    return Design(
        id=design.id,
        project_id=design.project_id,
        status=design.status,
        versions=versions,
        latest=_version(connection, company_id, design_id, versions[0].number),
        reviews=[Review.model_validate(step, from_attributes=True) for step in steps],
    )


def _version(connection: Connection, company_id: UUID, design_id: UUID, number: int) -> Version:
    row = connection.execute(
        select(design_versions, users.c.name.label("author"))
        .join(users, users.c.id == design_versions.c.author_id)
        .where(
            design_versions.c.company_id == company_id,
            design_versions.c.design_id == design_id,
            design_versions.c.number == number,
        )
    ).one_or_none()
    if row is None:
        raise ApiError(404, "not_found")
    return Version(
        number=row.number,
        saved_at=row.saved_at,
        author=row.author,
        settings=row.settings,
        motif_base64=base64.b64encode(row.motif).decode() if row.motif else None,
    )
