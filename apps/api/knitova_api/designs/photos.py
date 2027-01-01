"""Reference photos of a design. Reading them is in `photo_reading`."""

import hashlib
from collections.abc import Iterable
from enum import StrEnum
from io import BytesIO
from threading import Lock
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Request, Response
from PIL import Image
from pydantic import BaseModel
from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.engine import Connection

from knitova_api import storage
from knitova_api.accounts.security import SignedIn
from knitova_api.companies.access import as_member
from knitova_api.companies.activity import Kind, record
from knitova_api.companies.permissions import Permission
from knitova_api.database import assets, design_versions, designs
from knitova_api.errors import ApiError
from vision_engine.image_input import MAX_FILE_BYTES, ImageInputError, load_image

router = APIRouter(
    prefix="/api/v1/companies/{company_id}/designs/{design_id}/photos", tags=["photos"]
)

MAX_PHOTOS = 12
SMALL_PIXELS = 480

# An opened photo needs far more memory than its file, so they are opened one after another.
one_at_a_time = Lock()


class View(StrEnum):
    FRONT = "front"
    SIDE = "side"
    BACK = "back"
    TOP = "top"
    DETAIL = "detail"


class Size(StrEnum):
    FULL = "full"
    SMALL = "small"


class ViewChange(BaseModel):
    view: View


class Photo(BaseModel):
    id: UUID
    view: View
    width: int
    height: int


async def _received(request: Request) -> bytes:
    """The file is the whole request body. Reading stops at the limit."""
    data = bytearray()
    async for part in request.stream():
        data += part
        if len(data) > MAX_FILE_BYTES:
            raise ApiError(413, "photo_too_large")
    return bytes(data)


@router.get("")
def list_all(company_id: UUID, design_id: UUID, user_id: SignedIn) -> list[Photo]:
    with as_member(user_id, company_id) as (connection, _):
        _title(connection, company_id, design_id)
        rows = connection.execute(
            select(assets)
            .where(assets.c.company_id == company_id, assets.c.design_id == design_id)
            .order_by(assets.c.created_at, assets.c.id)
        ).all()
    return [Photo.model_validate(row, from_attributes=True) for row in rows]


@router.post("", status_code=201)
def add(
    company_id: UUID,
    design_id: UUID,
    view: View,
    user_id: SignedIn,
    data: Annotated[bytes, Depends(_received)],
) -> Photo:
    """Store a new copy of the photo, without the location and camera data of the file."""
    # Open the file before the company is locked, but only for people who may add it.
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        _check_room(connection, company_id, design_id)
    full, small, (width, height) = _copies(data)
    photo = Photo(id=uuid4(), view=view, width=width, height=height)
    try:
        with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
            title = _check_room(connection, company_id, design_id)
            connection.execute(
                insert(assets).values(
                    company_id=company_id,
                    design_id=design_id,
                    sha256=hashlib.sha256(full).hexdigest(),
                    **photo.model_dump(),
                )
            )
            record(connection, company_id, user_id, Kind.PHOTO_ADDED, title)
            storage.save(file_name(company_id, photo.id, Size.FULL), full)
            storage.save(file_name(company_id, photo.id, Size.SMALL), small)
    except BaseException:
        remove_files(company_id, [photo.id])
        raise
    return photo


@router.get("/{photo_id}", response_class=Response)
def read(
    company_id: UUID,
    design_id: UUID,
    photo_id: UUID,
    user_id: SignedIn,
    request: Request,
    size: Size = Size.FULL,
) -> Response:
    """The picture. A browser may keep it, but asks each time whether it may still show it."""
    with as_member(user_id, company_id) as (connection, _):
        sha256 = connection.execute(
            select(assets.c.sha256).where(
                assets.c.company_id == company_id,
                assets.c.design_id == design_id,
                assets.c.id == photo_id,
            )
        ).scalar_one_or_none()
    if sha256 is None:
        raise ApiError(404, "not_found")
    headers = {
        "Cache-Control": "private, no-cache",
        "ETag": f'"{sha256}-{size}"',
        "X-Content-Type-Options": "nosniff",
    }
    if request.headers.get("if-none-match") == headers["ETag"]:
        return Response(status_code=304, headers=headers)
    try:
        data = storage.read(file_name(company_id, photo_id, size))
    except FileNotFoundError:  # Removed since the check, or lost from the folder.
        raise ApiError(404, "not_found") from None
    return Response(data, media_type="image/jpeg", headers=headers)


@router.patch("/{photo_id}", status_code=204)
def change_view(
    company_id: UUID, design_id: UUID, photo_id: UUID, body: ViewChange, user_id: SignedIn
) -> None:
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        changed = connection.execute(
            update(assets)
            .where(
                assets.c.company_id == company_id,
                assets.c.design_id == design_id,
                assets.c.id == photo_id,
            )
            .values(view=body.view.value)
        ).rowcount
        if not changed:
            raise ApiError(404, "not_found")


@router.delete("/{photo_id}", status_code=204)
def remove(company_id: UUID, design_id: UUID, photo_id: UUID, user_id: SignedIn) -> None:
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        title = _title(connection, company_id, design_id)
        removed = connection.execute(
            delete(assets).where(
                assets.c.company_id == company_id,
                assets.c.design_id == design_id,
                assets.c.id == photo_id,
            )
        ).rowcount
        if not removed:
            raise ApiError(404, "not_found")
        record(connection, company_id, user_id, Kind.PHOTO_REMOVED, title)
    remove_files(company_id, [photo_id])


def photos_of(
    connection: Connection,
    company_id: UUID,
    *,
    design_id: UUID | None = None,
    project_id: UUID | None = None,
) -> list[UUID]:
    """Ask before deleting a design or project, then pass the answer to `remove_files`."""
    query = (
        select(assets.c.id)
        .join(designs, designs.c.id == assets.c.design_id)
        .where(assets.c.company_id == company_id)
    )
    if design_id:
        query = query.where(designs.c.id == design_id)
    if project_id:
        query = query.where(designs.c.project_id == project_id)
    return list(connection.execute(query).scalars())


def remove_files(company_id: UUID, photo_ids: Iterable[UUID]) -> None:
    """Call this after the transaction, so that an undone deletion keeps its files."""
    storage.remove(file_name(company_id, photo_id, size) for photo_id in photo_ids for size in Size)


def file_name(company_id: UUID, photo_id: UUID, size: Size) -> str:
    return f"{company_id}/{photo_id}-{size}.jpg"


def _title(connection: Connection, company_id: UUID, design_id: UUID) -> str:
    settings = connection.execute(
        select(design_versions.c.settings)
        .where(design_versions.c.company_id == company_id, design_versions.c.design_id == design_id)
        .order_by(design_versions.c.number.desc())
        .limit(1)
    ).scalar_one_or_none()
    if settings is None:
        raise ApiError(404, "not_found")
    return str(settings["title"])


def _check_room(connection: Connection, company_id: UUID, design_id: UUID) -> str:
    title = _title(connection, company_id, design_id)
    count = connection.execute(
        select(func.count()).where(
            assets.c.company_id == company_id, assets.c.design_id == design_id
        )
    ).scalar_one()
    if count >= MAX_PHOTOS:
        raise ApiError(409, "too_many_photos")
    return title


def _copies(data: bytes) -> tuple[bytes, bytes, tuple[int, int]]:
    """A full and a small JPEG image made from the pixels alone."""
    with one_at_a_time:
        try:
            image = Image.fromarray(load_image(data, background_hex="#FFFFFF").pixels)
        except ImageInputError:
            raise ApiError(422, "photo_unusable") from None
        size = image.size
        full = _jpeg(image)
        image.thumbnail((SMALL_PIXELS, SMALL_PIXELS))
        return full, _jpeg(image), size


def _jpeg(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=92, subsampling=0)
    return buffer.getvalue()
