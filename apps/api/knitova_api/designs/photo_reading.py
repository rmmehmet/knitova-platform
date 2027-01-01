"""Estimates from a reference photo. They are only shown; nothing is saved in a design."""

import base64
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select

from knitova_api import storage
from knitova_api.accounts.security import SignedIn
from knitova_api.companies.access import as_member
from knitova_api.companies.permissions import Permission
from knitova_api.database import assets
from knitova_api.designs.photos import Size, file_name, one_at_a_time
from knitova_api.errors import ApiError
from vision_engine.beanie_photo import PhotoNote, analyse_beanie_photo
from vision_engine.beanie_shape import Crown, PhotoAnalysisError, Pixels, Region
from vision_engine.image_input import load_image
from vision_engine.motif_photo import motif_png

router = APIRouter(
    prefix="/api/v1/companies/{company_id}/designs/{design_id}/photos/{photo_id}", tags=["photos"]
)

Point = tuple[int, int]


class Marked(BaseModel):
    """A rectangle in pixels of the photo, and where the crown of the beanie points."""

    left: Annotated[int, Field(ge=0)]
    top: Annotated[int, Field(ge=0)]
    right: int
    bottom: int
    crown: Crown = "up"

    @model_validator(mode="after")
    def _has_a_size(self) -> "Marked":
        if self.left >= self.right or self.top >= self.bottom:
            raise ValueError("The rectangle is empty.")
        return self


class MarkedBeanie(Marked):
    """`width_mm` is the real width of the flat beanie, measured by the user."""

    width_mm: Annotated[float, Field(gt=0, le=2000)]


class BeanieReading(BaseModel):
    """Every value is an estimate. `length_mm` is the beanie with its turn-up unfolded."""

    outline: list[Point]
    fold_line: tuple[Point, Point] | None
    color_hex: str
    length_mm: float | None
    turn_up_mm: float | None
    columns_per_10cm: float | None
    rows_per_10cm: float | None
    notes: list[PhotoNote]


class Motif(BaseModel):
    png_base64: str


@router.post("/beanie")
def read_beanie(
    company_id: UUID, design_id: UUID, photo_id: UUID, body: MarkedBeanie, user_id: SignedIn
) -> BeanieReading:
    data = _file(company_id, design_id, photo_id, user_id)
    with one_at_a_time:
        pixels = load_image(data).pixels
        region = _region(pixels, body)
        try:
            found = analyse_beanie_photo(pixels, body.width_mm, region, body.crown)
        except PhotoAnalysisError:
            raise ApiError(422, "photo_unclear") from None

    def rounded(value: float | None) -> float | None:
        return None if value is None else round(value)

    length = None if found.height_mm is None else found.height_mm + (found.turn_up_mm or 0)
    return BeanieReading(
        outline=list(found.shape.outline),
        fold_line=found.shape.fold_line,
        color_hex=found.shape.color_hex,
        length_mm=rounded(length),
        turn_up_mm=rounded(found.turn_up_mm),
        columns_per_10cm=rounded(found.columns_per_10cm),
        rows_per_10cm=rounded(found.rows_per_10cm),
        notes=list(found.notes),
    )


@router.post("/motif")
def cut_motif(
    company_id: UUID, design_id: UUID, photo_id: UUID, body: Marked, user_id: SignedIn
) -> Motif:
    data = _file(company_id, design_id, photo_id, user_id)
    with one_at_a_time:
        pixels = load_image(data).pixels
        try:
            image = motif_png(pixels, _region(pixels, body), body.crown)
        except PhotoAnalysisError:
            raise ApiError(422, "photo_unclear") from None
    return Motif(png_base64=base64.b64encode(image).decode())


def _file(company_id: UUID, design_id: UUID, photo_id: UUID, user_id: UUID) -> bytes:
    """The stored photo, for people who may edit the design it belongs to."""
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        known = connection.execute(
            select(assets.c.id).where(
                assets.c.company_id == company_id,
                assets.c.design_id == design_id,
                assets.c.id == photo_id,
            )
        ).scalar_one_or_none()
    if known is None:
        raise ApiError(404, "not_found")
    try:
        return storage.read(file_name(company_id, photo_id, Size.FULL))
    except FileNotFoundError:  # Removed since the check, or lost from the folder.
        raise ApiError(404, "not_found") from None


def _region(pixels: Pixels, marked: Marked) -> Region:
    """The rectangle, without what lies outside the photo."""
    height, width = pixels.shape[:2]
    if marked.left >= width or marked.top >= height:
        raise ApiError(422, "photo_unclear")
    return Region(marked.left, marked.top, min(marked.right, width), min(marked.bottom, height))
