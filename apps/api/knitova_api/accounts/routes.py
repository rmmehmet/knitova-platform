from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Response
from pydantic import BaseModel, SecretStr
from sqlalchemy import delete, func, insert, select, update

from handoff.texts import Language
from knitova_api.accounts import mail
from knitova_api.accounts.security import (
    SESSION_COOKIE,
    SESSION_LENGTH,
    SessionToken,
    SignedIn,
    create_link,
    create_session,
    fingerprint,
    hash_password,
    limit,
    password_matches,
    use_link,
)
from knitova_api.config import settings
from knitova_api.database import email_tokens, logins, sessions, transaction, users
from knitova_api.errors import ApiError
from knitova_api.fields import Address, Name, NewPassword
from knitova_api.platform.access import is_platform_admin

router = APIRouter(prefix="/api/v1", tags=["accounts"])

MOST_LOGINS = 10
MOST_MESSAGES = 5


class Registration(BaseModel):
    name: Name
    email: Address
    password: NewPassword
    language: Language = Language.EN


class Link(BaseModel):
    token: str


class Login(BaseModel):
    email: Address
    password: SecretStr


class Forgotten(BaseModel):
    email: Address
    language: Language = Language.EN


class Reset(BaseModel):
    token: str
    password: NewPassword


class Profile(BaseModel):
    name: Name


class Me(BaseModel):
    id: UUID
    name: str
    email: str
    platform_admin: bool


@router.post("/auth/register", status_code=202)
def register(body: Registration, tasks: BackgroundTasks) -> None:
    """Answers the same whether or not the address has an account; the e-mail tells."""
    limit("message", body.email, MOST_MESSAGES)
    password_hash = hash_password(body.password.get_secret_value())
    with transaction() as connection:
        connection.execute(  # Waits for a simultaneous registration of the same address.
            select(func.pg_advisory_xact_lock(func.hashtextextended(body.email, 0)))
        )
        user = connection.execute(
            select(users.c.id, users.c.confirmed_at).where(users.c.email == body.email)
        ).one_or_none()
        if user and user.confirmed_at:
            tasks.add_task(mail.send, body.email, "already_registered", body.language)
            return
        values = {"name": body.name, "password_hash": password_hash}
        if user:
            user_id: UUID = user.id
            connection.execute(update(users).where(users.c.id == user_id).values(values))
        else:
            user_id = uuid4()
            connection.execute(insert(users).values(id=user_id, email=body.email, **values))
        token = create_link(connection, user_id, "confirm")
    tasks.add_task(mail.send, body.email, "confirm", body.language, token)


@router.post("/auth/confirm", status_code=204)
def confirm(body: Link) -> None:
    with transaction() as connection:
        user_id = use_link(connection, body.token, "confirm")
        connection.execute(
            update(users).where(users.c.id == user_id).values(confirmed_at=func.now())
        )


@router.post("/auth/login", status_code=204)
def login(body: Login, response: Response) -> None:
    limit("login", body.email, MOST_LOGINS)
    with transaction() as connection:
        user = connection.execute(select(users).where(users.c.email == body.email)).one_or_none()
    right = password_matches(user.password_hash if user else None, body.password.get_secret_value())
    worked = bool(right and user and user.confirmed_at)
    # Also for an unknown address, without the address: the answer must not take less time.
    with transaction() as connection:
        # The application may add rows, not read them, so it does not ask for the new number.
        connection.execute(
            insert(logins).values(user_id=user.id if user else None, worked=worked).inline()
        )
    if not right:
        raise ApiError(401, "wrong_login")
    assert user
    if not user.confirmed_at:
        raise ApiError(403, "email_unconfirmed")
    with transaction() as connection:
        token = create_session(connection, user.id)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_LENGTH.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=settings().web_url.startswith("https:"),
    )


@router.post("/auth/logout", status_code=204)
def logout(response: Response, token: SessionToken = None) -> None:
    if token:
        with transaction() as connection:
            connection.execute(delete(sessions).where(sessions.c.token_hash == fingerprint(token)))
    response.delete_cookie(SESSION_COOKIE)


@router.post("/auth/forgot", status_code=202)
def forgot(body: Forgotten, tasks: BackgroundTasks) -> None:
    limit("message", body.email, MOST_MESSAGES)
    with transaction() as connection:
        user_id: UUID | None = connection.execute(
            select(users.c.id).where(users.c.email == body.email)
        ).scalar_one_or_none()
        if user_id is None:
            return
        token = create_link(connection, user_id, "reset")
    tasks.add_task(mail.send, body.email, "reset", body.language, token)


@router.post("/auth/reset", status_code=204)
def reset(body: Reset) -> None:
    """The link proves the address, so it is confirmed as well. Every session ends."""
    password_hash = hash_password(body.password.get_secret_value())
    with transaction() as connection:
        user_id = use_link(connection, body.token, "reset")
        connection.execute(
            update(users)
            .where(users.c.id == user_id)
            .values(
                password_hash=password_hash,
                confirmed_at=func.coalesce(users.c.confirmed_at, func.now()),
            )
        )
        connection.execute(delete(sessions).where(sessions.c.user_id == user_id))
        connection.execute(delete(email_tokens).where(email_tokens.c.user_id == user_id))


@router.get("/me")
def me(user_id: SignedIn) -> Me:
    with transaction() as connection:
        user = connection.execute(select(users).where(users.c.id == user_id)).one()
        admin = is_platform_admin(connection, user_id)
    return Me(id=user.id, name=user.name, email=user.email, platform_admin=admin)


@router.patch("/me")
def change_me(body: Profile, user_id: SignedIn) -> Me:
    with transaction() as connection:
        connection.execute(update(users).where(users.c.id == user_id).values(name=body.name))
    return me(user_id)
