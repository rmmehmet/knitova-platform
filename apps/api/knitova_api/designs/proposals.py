"""Descriptions in plain language, read into proposed settings. Nothing is saved in a design."""

from datetime import timedelta
from functools import cache
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import AfterValidator, BaseModel, StringConstraints
from sqlalchemy import func, insert, select, update

from ai_engine.claude import ClaudeProvider
from ai_engine.instructions import PROMPT_VERSION
from ai_engine.local import LocalProvider
from ai_engine.proposal import Proposal, propose
from ai_engine.provider import (
    Answer,
    LanguageProvider,
    ProviderError,
    ProviderName,
    ProviderRefusedError,
    ProviderUnavailableError,
)
from knitova_api.accounts.security import SignedIn
from knitova_api.companies.access import as_member
from knitova_api.companies.permissions import Permission
from knitova_api.config import settings
from knitova_api.database import ai_requests
from knitova_api.errors import ApiError
from knitova_api.fields import plain_text

router = APIRouter(prefix="/api/v1/companies/{company_id}/proposals", tags=["proposals"])


@cache
def _claude(api_key: str) -> ClaudeProvider:
    return ClaudeProvider(api_key)


@cache
def _local(model: str) -> LocalProvider:
    return LocalProvider(model)


def language_provider() -> LanguageProvider | None:
    """None when `.env` names neither. The local model comes first: it is free and private.

    Keys of other programs are not used.
    """
    if model := settings().local_model:
        return _local(model)
    key = settings().anthropic_api_key
    return _claude(key.get_secret_value()) if key and key.get_secret_value() else None


Provider = Annotated[LanguageProvider | None, Depends(language_provider)]


class Description(BaseModel):
    """`layers` is the current setting. It counts when the description states no layers."""

    description: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=2000),
        AfterValidator(plain_text),
    ]
    layers: Literal[1, 2]


class Availability(BaseModel):
    provider: ProviderName | None


@router.get("")
def availability(company_id: UUID, user_id: SignedIn, provider: Provider) -> Availability:
    with as_member(user_id, company_id):
        return Availability(provider=provider.name if provider else None)


@router.post("")
def create(company_id: UUID, body: Description, user_id: SignedIn, provider: Provider) -> Proposal:
    """Only the description goes to the provider."""
    with as_member(user_id, company_id, Permission.EDIT_DESIGNS) as (connection, _):
        if provider is None:
            raise ApiError(503, "ai_not_configured")
        # The company is locked here, so two requests cannot both take the last place.
        used = connection.execute(
            select(func.count())
            .select_from(ai_requests)
            .where(
                ai_requests.c.company_id == company_id,
                ai_requests.c.at > func.now() - timedelta(days=1),
            )
        ).scalar_one()
        if used >= settings().ai_daily_limit:
            raise ApiError(429, "ai_limit_reached")
        request_id = connection.execute(
            insert(ai_requests)
            .values(
                company_id=company_id,
                user_id=user_id,
                prompt_version=PROMPT_VERSION,
                result="started",
            )
            .returning(ai_requests.c.id)
        ).scalar_one()

    # The provider may need a minute. Nothing is locked meanwhile.
    try:
        result = propose(body.description, provider, body.layers)
    except ProviderUnavailableError:
        _finish(company_id, user_id, request_id, "unavailable")
        raise ApiError(502, "ai_unavailable") from None
    except ProviderError as error:
        refused = isinstance(error, ProviderRefusedError)
        _finish(company_id, user_id, request_id, "refused" if refused else "invalid")
        raise ApiError(502, "ai_invalid_reading") from None
    _finish(company_id, user_id, request_id, "answered", result.answer)
    return result.proposal


def _finish(
    company_id: UUID, user_id: UUID, request_id: int, result: str, answer: Answer | None = None
) -> None:
    with as_member(user_id, company_id) as (connection, _):
        connection.execute(
            update(ai_requests)
            .where(ai_requests.c.company_id == company_id, ai_requests.c.id == request_id)
            .values(
                result=result,
                model=answer.model if answer else None,
                input_tokens=answer.input_tokens if answer else None,
                output_tokens=answer.output_tokens if answer else None,
            )
        )
