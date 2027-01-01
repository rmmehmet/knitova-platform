"""Passwords, secret links, sessions and limits on repeated attempts."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Cookie, Depends
from sqlalchemy import delete, func, insert, select
from sqlalchemy.engine import Connection

from knitova_api.database import attempts, email_tokens, sessions, transaction, users
from knitova_api.errors import ApiError

SESSION_COOKIE = "knitova_session"
SESSION_LENGTH = timedelta(days=14)
LINK_LENGTH = {"confirm": timedelta(days=2), "reset": timedelta(hours=1)}
ATTEMPT_WINDOW = timedelta(minutes=15)

type Purpose = Literal["confirm", "reset"]

_hasher = PasswordHasher()  # Argon2id with the library's recommended cost.
# Checked for unknown addresses, so that they take as long as a wrong password.
_NO_PASSWORD = _hasher.hash(secrets.token_urlsafe())


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def password_matches(stored: str | None, password: str) -> bool:
    try:
        _hasher.verify(stored or _NO_PASSWORD, password)
    except VerifyMismatchError:
        return False
    return stored is not None


def fingerprint(secret: str) -> bytes:
    """Random secrets need no slow hash."""
    return hashlib.sha256(secret.encode()).digest()


def limit(action: str, address: str, most: int) -> None:
    """Count this attempt, and refuse when there were too many for the address."""
    key = fingerprint(f"{action}:{address}")
    oldest = datetime.now(UTC) - ATTEMPT_WINDOW
    with transaction() as connection:  # Its own transaction: refused attempts count as well.
        connection.execute(delete(attempts).where(attempts.c.at < oldest))
        connection.execute(insert(attempts).values(id=uuid4(), key=key))
        count = connection.execute(
            select(func.count()).select_from(attempts).where(attempts.c.key == key)
        ).scalar_one()
    if count > most:
        raise ApiError(429, "too_many_attempts")


def create_link(connection: Connection, user_id: UUID, purpose: Purpose) -> str:
    """A new secret for an e-mail link. Earlier links for the same purpose stop working."""
    token = secrets.token_urlsafe(32)
    connection.execute(
        delete(email_tokens).where(
            email_tokens.c.user_id == user_id, email_tokens.c.purpose == purpose
        )
    )
    connection.execute(
        insert(email_tokens).values(
            token_hash=fingerprint(token),
            user_id=user_id,
            purpose=purpose,
            expires_at=datetime.now(UTC) + LINK_LENGTH[purpose],
        )
    )
    return token


def use_link(connection: Connection, token: str, purpose: Purpose) -> UUID:
    """Deleting and reading in one step lets only one of two simultaneous requests succeed."""
    user_id: UUID | None = connection.execute(
        delete(email_tokens)
        .where(
            email_tokens.c.token_hash == fingerprint(token),
            email_tokens.c.purpose == purpose,
            email_tokens.c.expires_at > func.now(),
        )
        .returning(email_tokens.c.user_id)
    ).scalar_one_or_none()
    if user_id is None:
        raise ApiError(400, "link_invalid")
    return user_id


def create_session(connection: Connection, user_id: UUID) -> str:
    token = secrets.token_urlsafe(32)
    connection.execute(
        delete(sessions).where(sessions.c.user_id == user_id, sessions.c.expires_at <= func.now())
    )
    connection.execute(
        insert(sessions).values(
            token_hash=fingerprint(token),
            user_id=user_id,
            expires_at=datetime.now(UTC) + SESSION_LENGTH,
        )
    )
    return token


type SessionToken = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def _signed_in_user(token: SessionToken = None) -> UUID:
    if token:
        with transaction() as connection:
            user_id: UUID | None = connection.execute(
                select(users.c.id)
                .join(sessions, sessions.c.user_id == users.c.id)
                .where(
                    sessions.c.token_hash == fingerprint(token),
                    sessions.c.expires_at > func.now(),
                )
            ).scalar_one_or_none()
        if user_id:
            return user_id
    raise ApiError(401, "signed_out")


SignedIn = Annotated[UUID, Depends(_signed_in_user)]
