"""Make or remove a platform admin. No page and no request can do this."""

import argparse
from collections.abc import Sequence

from sqlalchemy import create_engine, delete, select
from sqlalchemy.dialects.postgresql import insert

from knitova_api.config import settings
from knitova_api.database import platform_admins, users


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Make or remove a KNITOVA platform admin.")
    parser.add_argument("action", choices=("add", "remove"))
    parser.add_argument("email", help="the address of an existing account")
    given = parser.parse_args(arguments)
    email = given.email.strip().lower()

    # The application itself may only read this table, so this signs in as its owner.
    engine = create_engine(
        settings().migration_database_url.get_secret_value(), hide_parameters=True
    )
    try:
        with engine.begin() as connection:
            user_id = connection.execute(
                select(users.c.id).where(users.c.email == email, users.c.confirmed_at.is_not(None))
            ).scalar_one_or_none()
            if user_id is None:
                raise SystemExit(f"No confirmed account has the address {email}.")
            if given.action == "add":
                connection.execute(
                    insert(platform_admins).values(user_id=user_id).on_conflict_do_nothing()
                )
                print(f"{email} is a platform admin.")
            else:
                connection.execute(
                    delete(platform_admins).where(platform_admins.c.user_id == user_id)
                )
                print(f"{email} is not a platform admin.")
    finally:
        engine.dispose()
