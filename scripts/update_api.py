"""Writes `web/openapi.json`, from which the web interface knows the API of the server.

    cd server && uv run python ../scripts/update_api.py [--check]

With `--check` it changes nothing, and fails if the file is out of date.
"""

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "web" / "openapi.json"
sys.path.insert(0, str(ROOT / "server"))


def describe_api() -> str:
    from hunsource.core.config import Config
    from hunsource.startup import Services, create_app

    with tempfile.TemporaryDirectory() as folder:
        config = Config(data_dir=Path(folder), web_dir=Path(folder))
        services = Services(config)
        description = create_app(config, services).openapi()
        services.db.close()
    return json.dumps(description, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main() -> int:
    description = describe_api()
    if "--check" not in sys.argv:
        FILE.write_text(description, encoding="utf-8", newline="\n")
    elif not FILE.is_file() or FILE.read_text(encoding="utf-8") != description:
        print("web/openapi.json is out of date: cd server && uv run python ../scripts/update_api.py")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
