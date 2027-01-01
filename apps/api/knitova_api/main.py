"""The API. For now it only calculates designs, for use on this computer.

There are no accounts yet, so it must not be reachable from a network.
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from handoff.package import ExportBlockedError
from handoff.texts import TEXTS, Language
from knitova_api.designs import router
from pipeline.problems import setting_problems
from pipeline.texts import COMMAND_TEXTS, SettingsError

app = FastAPI(title="KNITOVA API", version="0.0.0")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
app.include_router(router)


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


def _problem(messages: list[str]) -> JSONResponse:
    return JSONResponse({"messages": messages}, status_code=422)


async def _language(request: Request) -> Language:
    body = await request.json()
    return Language(body.get("language", Language.EN))
