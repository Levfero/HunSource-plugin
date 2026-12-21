"""Every required check in a single command; CI runs the same one.

    python scripts/check.py            # formatting, lint, types, module boundaries, tests
    python scripts/check.py server     # only the server; the other areas are `web` and `site` (the guide)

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
        # Already running in the environment of the project (CI, container).
        python, zizmor = [sys.executable], [str(Path(sys.executable).with_name("zizmor"))]
    elif uv := shutil.which("uv"):
        python, zizmor = [uv, "run", "--frozen", "python"], [uv, "run", "--frozen", "zizmor"]
    else:
        sys.exit("Checking the server requires uv: https://docs.astral.sh/uv/")
    ruff = ["--config", "pyproject.toml", ".", "../scripts"]
    return [
        ("formatting", [*python, "-m", "ruff", "format", "--check", *ruff]),
        ("Ruff", [*python, "-m", "ruff", "check", *ruff]),
        ("basedpyright", [*python, "-m", "basedpyright"]),
        (
            "module boundaries",
            [*python, "-c", "from importlinter.cli import lint_imports_command as run; run()"],
        ),
        ("description of the API", [*python, "../scripts/update_api.py", "--check"]),
        ("security of the pipeline", [*zizmor, "--offline", "--quiet", "../.github"]),
        (
            "pytest",
            [*python, "-m", "pytest", "-q", "--cov=hunsource", "--cov-report=term-missing:skip-covered"],
        ),
    ]


def web_steps() -> list[tuple[str, list[str]]]:
    npm = shutil.which("npm")
    if not npm:
        sys.exit("Checking the web interface requires Node.js: https://nodejs.org/")
    if not (ROOT / "web" / "node_modules").is_dir():
        sys.exit("The packages of the web interface are missing: cd web && npm ci")
    return [
        ("Biome", [npm, "run", "--silent", "lint"]),
        ("unused code", [npm, "run", "--silent", "unused"]),
        ("types and build", [npm, "run", "--silent", "build"]),
        ("Vitest", [npm, "run", "--silent", "test"]),
    ]


def guide_steps() -> list[tuple[str, list[str]]]:
    npm = shutil.which("npm")
    if not npm:
        sys.exit("Checking the guide requires Node.js: https://nodejs.org/")
    if not (ROOT / "site" / "node_modules").is_dir():
        sys.exit("The packages of the guide are missing: cd site && npm ci")
    if not (ROOT / "web" / "node_modules").is_dir():
        sys.exit("The packages of the web interface are missing (needed for the demo): cd web && npm ci")
    return [("build, links, both languages", [npm, "run", "--silent", "build"])]


AREAS = {"server": server_steps, "web": web_steps, "site": guide_steps}


def main() -> int:
    for stream in (sys.stdout, sys.stderr):  # keeps accents readable in a pipe on Windows
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Runs the checks of the project.")
    parser.add_argument("areas", nargs="*", metavar="area", help=f"{', '.join(AREAS)}; all by default")
    areas = parser.parse_args().areas or list(AREAS)
    if unknown := set(areas) - set(AREAS):
        parser.error(f"unknown area: {', '.join(sorted(unknown))}")

    env = {**os.environ, "PYTHONUTF8": "1", "ASTRO_TELEMETRY_DISABLED": "1"}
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
