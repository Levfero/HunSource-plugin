"""Command line: `python -m hunsource serve | add-user NAME | add-tracker TRACKER USERNAME`."""

import argparse
import asyncio
import getpass
import sys

import uvicorn

from hunsource.areas.discovery import Credentials, available_trackers
from hunsource.core.config import Config
from hunsource.core.errors import AppError
from hunsource.core.log import configure_logging
from hunsource.startup import Services, create_app


def main() -> int:
    parser = argparse.ArgumentParser(prog="hunsource", description="HunSource - Nuvio")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("serve", help="a szerver indítása")
    user = commands.add_parser("add-user", help="új felhasználó; kiírja a kiegészítő címét")
    user.add_argument("name")
    tracker = commands.add_parser("add-tracker", help="trackerfiók; a jelszót bekéri")
    tracker.add_argument("tracker", choices=sorted(available_trackers()))
    tracker.add_argument("username")
    tracker.add_argument("--2fa", dest="two_factor", action="store_true", help="kétlépcsős azonosítás")
    arguments = parser.parse_args()

    configure_logging()
    config = Config()
    services = Services(config)
    if arguments.command == "serve":
        uvicorn.run(create_app(config, services), host="0.0.0.0", port=config.port, access_log=False)
        return 0
    try:
        if arguments.command == "add-user":
            created = asyncio.run(services.accounts.create(arguments.name))
            print(f"{config.base_url}/api/{created.api_key}/stremio/manifest.json")
        else:
            password = getpass.getpass("Jelszó: ")
            secret = getpass.getpass("A 2FA titkos kulcsa: ") if arguments.two_factor else None
            credentials = Credentials(arguments.username, password, secret)
            asyncio.run(services.discovery.add_tracker(arguments.tracker, credentials))
            print("A trackerfiók elmentve. A szervert újra kell indítani.")
    except AppError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
