"""Command line: `python -m hunsource serve | reset-password NAME`."""

import argparse
import asyncio
import getpass
import sys

import uvicorn

from hunsource.adapters.https import GOODBYE_SECONDS
from hunsource.areas.accounts import Accounts
from hunsource.core.config import Config
from hunsource.core.db import Database
from hunsource.core.errors import AppError
from hunsource.core.log import configure_logging
from hunsource.startup import Services, create_app


def main() -> int:
    parser = argparse.ArgumentParser(prog="hunsource", description="HunSource - Nuvio")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("serve", help="a szerver indítása")
    reset = commands.add_parser("reset-password", help="új jelszó, ha a régi elveszett; futás közben is")
    reset.add_argument("name")
    arguments = parser.parse_args()

    configure_logging()
    config = Config()
    if arguments.command == "serve":
        app = create_app(config, Services(config))
        # A player keeps its connection open for hours; without a limit the server would wait for it to leave.
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=config.port,
            access_log=False,
            timeout_graceful_shutdown=GOODBYE_SECONDS,
        )
        return 0
    try:
        asyncio.run(_reset_password(config, arguments.name))
    except AppError as error:
        print(error, file=sys.stderr)
        return 1
    print("Az új jelszó elmentve.")
    return 0


async def _reset_password(config: Config, name: str) -> None:
    db = Database(config.database_path)
    try:
        db.prepare()
        accounts = Accounts(db)
        user = await accounts.by_name(name)
        await accounts.set_password(user.id, getpass.getpass("Új jelszó: "))
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
