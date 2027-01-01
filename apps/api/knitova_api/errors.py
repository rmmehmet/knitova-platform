"""Errors that the interface can explain. Each has a stable code instead of a sentence."""

from typing import Literal

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

Code = Literal[
    "signed_out",
    "wrong_login",
    "email_unconfirmed",
    "link_invalid",
    "too_many_attempts",
    "other_site",
    "not_found",
    "forbidden",
    "last_owner",
    "already_member",
    "other_address",
    "version_conflict",
    "status_changed",
    "note_needed",
    "photo_unusable",
    "photo_too_large",
    "too_many_photos",
    "photo_unclear",
    "ai_not_configured",
    "ai_limit_reached",
    "ai_unavailable",
    "ai_invalid_reading",
]


class ApiError(Exception):
    def __init__(self, status: int, code: Code) -> None:
        super().__init__(code)
        self.status = status
        self.code = code


async def api_error(request: Request, error: ApiError) -> JSONResponse:
    return JSONResponse({"code": error.code}, status_code=error.status)


async def invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
    """Name the fields only. The values may hold a password."""
    names = [str(item["loc"][1]) for item in error.errors() if len(item["loc"]) > 1]
    return JSONResponse({"code": "invalid", "fields": list(dict.fromkeys(names))}, status_code=422)
