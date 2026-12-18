"""Logging. Keys, tokens and full URLs must never be logged."""

import logging


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # These would log the full URL of every request, which may contain a password or a key.
    for name in ("httpx2", "httpcore2", "uvicorn.access"):
        logging.getLogger(name).setLevel(logging.WARNING)


def describe(error: BaseException) -> str:
    """Describes an error for the log: only its type, because its text may contain a URL or credentials."""
    cause = error.__cause__
    return type(error).__name__ + (f" < {type(cause).__name__}" if cause else "")
