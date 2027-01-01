"""A PostgreSQL database for development, used only by this project.

It uses the PostgreSQL programs installed on the computer, but keeps its own data in
`.postgres/` and its own port. An existing PostgreSQL server and its data are not touched.
"""

import os
import secrets
import shutil
import subprocess
from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / ".postgres" / "data"
LOG = ROOT / ".postgres" / "server.log"
ENV_FILE = ROOT / ".env"
PORT = 5433
DATABASES = ("knitova", "knitova_test")


# On Windows the database would share the console of the program that starts it, and break when
# that program is closed. A hidden console of its own keeps it running.
_OWN_CONSOLE: int = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def prepare() -> None:
    """Create the database on first use, and start it if it is not running."""
    if not DATA.exists():
        _create()
    elif not _is_running():
        _start()


def _create() -> None:
    if ENV_FILE.exists():
        raise SystemExit(f"{ENV_FILE} exists, but {DATA} does not. Move .env away and try again.")
    admin, owner, app = (secrets.token_urlsafe(24) for _ in range(3))
    password_file = DATA.parent / "initial-password"
    DATA.parent.mkdir(exist_ok=True)
    password_file.write_text(admin, "utf-8")
    try:
        _run(
            "initdb",
            f"--pgdata={DATA}",
            "--username=postgres",
            "--auth=scram-sha-256",
            f"--pwfile={password_file}",
            "--encoding=UTF8",
            "--no-locale",
        )
    finally:
        password_file.unlink()
    with (DATA / "postgresql.conf").open("a", encoding="utf-8") as settings:
        settings.write(f"\nlisten_addresses = '127.0.0.1'\nport = {PORT}\n")
    _start()

    with psycopg.connect(
        host="127.0.0.1", port=PORT, user="postgres", password=admin, autocommit=True
    ) as connection:
        for name, password in (("knitova_owner", owner), ("knitova_app", app)):
            connection.execute(
                sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                    sql.Identifier(name), sql.Literal(password)
                )
            )
        for database in DATABASES:
            identifier = sql.Identifier(database)
            connection.execute(sql.SQL("CREATE DATABASE {} OWNER knitova_owner").format(identifier))
            connection.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(identifier))
            connection.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO knitova_app").format(identifier)
            )

    address = f"127.0.0.1:{PORT}/{DATABASES[0]}"
    ENV_FILE.write_text(
        f"KNITOVA_DATABASE_URL=postgresql+psycopg://knitova_app:{app}@{address}\n"
        f"KNITOVA_MIGRATION_DATABASE_URL=postgresql+psycopg://knitova_owner:{owner}@{address}\n"
        "KNITOVA_WEB_URL=http://localhost:3000\n"
        "\n# Administrator of the development database; the application does not use it.\n"
        f"DEV_DATABASE_ADMIN_PASSWORD={admin}\n",
        "utf-8",
    )


def _is_running() -> bool:
    status = subprocess.run(
        [_program("pg_ctl"), "status", f"--pgdata={DATA}"], capture_output=True, check=False
    )
    return status.returncode == 0


def _start() -> None:
    _run("pg_ctl", "start", "--wait", f"--pgdata={DATA}", f"--log={LOG}")


def _run(name: str, *arguments: str) -> None:
    # The server inherits open pipes and would keep this program waiting, so there are none.
    result = subprocess.run(
        [_program(name), *arguments],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=_OWN_CONSOLE,
    )
    if result.returncode != 0:
        raise SystemExit(f"{name} failed. See {LOG}.")


def _program(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    installed = Path(os.environ.get("ProgramFiles", "")) / "PostgreSQL"
    versions = sorted(installed.glob(f"*/bin/{name}.exe"), key=lambda path: path.parts[-3])
    if not versions:
        raise SystemExit("PostgreSQL is not installed. Get it from https://www.postgresql.org.")
    return str(versions[-1])


if __name__ == "__main__":
    prepare()
    print(f"The development database is running on port {PORT}.")
