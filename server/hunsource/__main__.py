"""Command line: `python -m hunsource serve | reset-password | restore | import-stremhu | forget-stremhu`."""

import argparse
import asyncio
import getpass
import logging
import os
import sys
from pathlib import Path

import uvicorn

from hunsource.adapters.https import GOODBYE_SECONDS
from hunsource.adapters.stremhu import OldServer, forget, give_to_user, take_over
from hunsource.areas.accounts import Accounts
from hunsource.core.backup import restore
from hunsource.core.config import Config
from hunsource.core.db import Database
from hunsource.core.errors import AppError, InvalidRequest
from hunsource.core.log import RecentLog, configure_logging
from hunsource.startup import Services, create_app

logger = logging.getLogger("hunsource")

_USER_ID = 1000  # the user of the container, see the Dockerfile


def main() -> int:
    parser = argparse.ArgumentParser(prog="hunsource", description="HunSource")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("serve", help="a szerver indítása")
    reset = commands.add_parser("reset-password", help="új jelszó, ha a régi elveszett; futás közben is")
    reset.add_argument("name")
    put_back = commands.add_parser(
        "restore", help="egy biztonsági mentés visszaállítása; a szerver nem futhat"
    )
    put_back.add_argument("file", type=Path, help="a mentés neve vagy elérési útja")
    import_old = commands.add_parser("import-stremhu", help="átköltözés a StremHU Source adataival")
    forget_old = commands.add_parser("forget-stremhu", help="a régi szerver adatainak végleges törlése")
    for command in (import_old, forget_old):
        command.add_argument("folder", nargs="?", type=Path, help="a régi adatmappa; alapból a mostani")
    arguments = parser.parse_args()

    configure_logging()
    config = Config()
    if arguments.command == "serve":
        return _serve(config)
    try:
        match arguments.command:
            case "reset-password":
                asyncio.run(_reset_password(config, arguments.name))
            case "restore":
                _restore(config, arguments.file)
            case "import-stremhu":
                asyncio.run(_import(config, arguments.folder or config.data_dir))
            case "forget-stremhu":
                _forget(arguments.folder or config.data_dir)
    except AppError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _serve(config: Config) -> int:
    with RecentLog(config.log_dir) as log:
        try:
            code, starts_again = _run_server(config, log)
        except Exception:
            logger.exception("A szerver váratlan hiba miatt leállt.")
            return 1
    if starts_again:
        # The same process goes on as a new program, so a container does not even notice it.
        os.execv(sys.executable, [sys.executable, *sys.orig_argv[1:]])  # noqa: S606
    return code


def _run_server(config: Config, log: RecentLog) -> tuple[int, bool]:
    """The exit code, and whether the server should start again."""
    starts_again = False

    def restart() -> None:
        nonlocal starts_again
        starts_again = server.should_exit = True

    app = create_app(config, Services(config, log=log), restart)
    # A player keeps its connection open for hours; without a limit the server would wait for it to leave.
    options = uvicorn.Config(
        app,
        host="0.0.0.0",  # noqa: S104 - the players are on other devices
        port=config.port,
        log_config=None,  # its lines go where ours do
        access_log=False,
        timeout_graceful_shutdown=GOODBYE_SECONDS,
    )
    server = uvicorn.Server(options)
    server.run()
    return 0 if server.started else 1, starts_again


async def _reset_password(config: Config, name: str) -> None:
    db = Database(config.database_path)
    try:
        db.prepare()
        accounts = Accounts(db)
        user = await accounts.by_name(name)
        await accounts.set_password(user.id, getpass.getpass("Új jelszó: "))
        print("Az új jelszó elmentve.")
    finally:
        db.close()


def _restore(config: Config, file: Path) -> None:
    restore(file if file.is_file() else config.data_dir / "backups" / file.name, config.data_dir)
    print("A mentés visszaállítva. Az eddigi állapotról is készült mentés. Most elindíthatod a szervert.")


async def _import(config: Config, folder: Path) -> None:
    old = OldServer(folder)
    services = Services(config)
    try:
        report = await take_over(
            old,
            services.accounts,
            services.preferences,
            services.discovery,
            services.engine,
            services.retention,
        )
    finally:
        services.db.close()
    if key := old.signing_key():
        config.signing_key_file.write_text(key, encoding="utf-8")
    give_to_user(config.data_dir, _USER_ID)
    print(f"Átköltözött: {report.users} felhasználó, {report.trackers} tracker, {report.torrents} torrent.")
    if not key:
        print("A régi lejátszási hivatkozások nem fognak működni: nincs meg a régi aláírókulcs.")
    for problem in report.problems:
        print(f"Kimaradt: {problem}")
    print("A jelszavak nem költöztek át: a szervert megnyitva, a saját neveddel hozd létre a rendszergazdát.")


def _forget(folder: Path) -> None:
    old = OldServer(folder)
    print("Ez végleg törli a régi szerver adatbázisát és fájljait. Utána nem lehet visszatérni rá.")
    if input("Biztos? Írd be, hogy igen: ").strip().lower() != "igen":
        raise InvalidRequest("Nem töröltem semmit.")
    forget(old)
    print("A régi szerver adatai törölve.")


if __name__ == "__main__":
    sys.exit(main())
