"""Every required check in a single command; CI runs the same one.

    python scripts/check.py            # formatting, lint, types, module boundaries, tests

It never fixes or rewrites anything. It stops at the first failure with a non-zero exit code.
"""

import argparse
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER_TOOLS = ("ruff", "basedpyright", "importlinter", "pytest")


def server_steps() -> list[tuple[str, list[str]]]:
    if all(importlib.util.find_spec(tool) for tool in SERVER_TOOLS):
        python = [sys.executable]  # already running in the project environment (CI, container)
    elif uv := shutil.which("uv"):
        python = [uv, "run", "--frozen", "python"]
    else:
        sys.exit("Checking the server requires uv: https://docs.astral.sh/uv/")
    return [
        ("formatting", [*python, "-m", "ruff", "format", "--check", "."]),
        ("Ruff", [*python, "-m", "ruff", "check", "."]),
        ("basedpyright", [*python, "-m", "basedpyright"]),
        ("module boundaries", [*python, "-c", "from importlinter.cli import lint_imports_command as run; run()"]),
        ("pytest", [*python, "-m", "pytest", "-q"]),
    ]


AREAS = {"server": server_steps}


def main() -> int:
    for stream in (sys.stdout, sys.stderr):  # keeps accents readable in a pipe on Windows
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Runs the checks of the project.")
    parser.add_argument("areas", nargs="*", metavar="area", help=f"{', '.join(AREAS)}; all by default")
    areas = parser.parse_args().areas or list(AREAS)
    if unknown := set(areas) - set(AREAS):
        parser.error(f"unknown area: {', '.join(sorted(unknown))}")

    env = {**os.environ, "PYTHONUTF8": "1"}
    for area in areas:
        for name, command in AREAS[area]():
            print(f"\n=== {area}: {name}", flush=True)
            started = time.monotonic()
            code = subprocess.run(command, cwd=ROOT / area, env=env, check=False).returncode
            if code:
                print(f"\nFAILED: {area}: {name} (exit code: {code})", flush=True)
                return 1
            print(f"ok, {time.monotonic() - started:.0f} s", flush=True)
    print(f"\nAll checks passed: {', '.join(areas)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
