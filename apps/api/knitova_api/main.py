"""The API: accounts, companies, projects and designs, for use on this computer.

It does not limit requests per sender yet, so it must not be reachable from a network.
"""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from handoff.package import ExportBlockedError
from handoff.texts import TEXTS, Language
from knitova_api.accounts.routes import router as accounts
from knitova_api.companies.activity import router as activity
from knitova_api.companies.invitations import router as invitations
from knitova_api.companies.machines import router as machines
from knitova_api.companies.routes import router as companies
from knitova_api.config import settings
from knitova_api.designs.photo_reading import router as photo_reading
from knitova_api.designs.photos import router as photos
from knitova_api.designs.projects import router as projects
from knitova_api.designs.proposals import router as proposals
from knitova_api.designs.routes import router as designs
from knitova_api.errors import ApiError, api_error, invalid_request
from knitova_api.platform.routes import router as platform
from machine_engine.shima_trial import UnsupportedPatternError
from pipeline.problems import setting_problems
from pipeline.texts import COMMAND_TEXTS, SettingsError

app = FastAPI(title="KNITOVA API", version="0.0.0")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
for router in (
    accounts,
    companies,
    invitations,
    activity,
    machines,
    projects,
    designs,
    photos,
    photo_reading,
    proposals,
    platform,
):
    app.include_router(router)
app.exception_handler(ApiError)(api_error)
app.exception_handler(RequestValidationError)(invalid_request)


@app.middleware("http")
async def _refuse_other_sites(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Browsers name the site that sends a change. Only the web interface may send one."""
    origin = request.headers.get("origin")
    if origin and request.method not in ("GET", "HEAD") and origin != settings().web_url:
        return JSONResponse({"code": "other_site"}, status_code=403)
    return await call_next(request)


class Health(BaseModel):
    status: str


@app.get("/api/v1/health")
def health() -> Health:
    return Health(status="ok")


@app.exception_handler(SettingsError)
async def _settings_error(request: Request, error: SettingsError) -> JSONResponse:
    return _problem([error.text(await _language(request))])


@app.exception_handler(ValidationError)
async def _validation_error(request: Request, error: ValidationError) -> JSONResponse:
    return _problem(list(setting_problems(error, await _language(request))))


@app.exception_handler(ExportBlockedError)
async def _export_blocked(request: Request, error: ExportBlockedError) -> JSONResponse:
    language = await _language(request)
    checks = TEXTS[language].checks
    problems = dict.fromkeys(checks[message.code].problem for message in error.report.messages)
    return _problem([COMMAND_TEXTS[language].not_written, *problems])


@app.exception_handler(UnsupportedPatternError)
async def _unsupported(request: Request, error: UnsupportedPatternError) -> JSONResponse:
    texts = COMMAND_TEXTS[await _language(request)]
    return _problem([texts.trial_refused.format(reason=texts.trial_reasons[error.reason])])


def _problem(messages: list[str]) -> JSONResponse:
    return JSONResponse({"messages": messages}, status_code=422)


async def _language(request: Request) -> Language:
    """From the address, or from the request itself."""
    if asked := request.query_params.get("language"):
        return Language(asked)
    if request.method == "GET":  # Without a body.
        return Language.EN
    body = await request.json()
    return Language(body.get("language", Language.EN))
