"""Logging. Keys, tokens and full URLs must never be logged."""

import logging
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime

_MAX_LINES = 2000


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # These would log the full URL of every request, which may contain a password or a key.
    for name in ("httpx2", "httpcore2", "uvicorn.access"):
        logging.getLogger(name).setLevel(logging.WARNING)


def describe(error: BaseException) -> str:
    """Describes an error for the log: only its type, because its text may contain a URL or credentials."""
    cause = error.__cause__
    return type(error).__name__ + (f" < {type(cause).__name__}" if cause else "")


@dataclass(frozen=True, slots=True)
class LogLine:
    at: datetime
    level: str
    origin: str  # the module it comes from
    text: str


class RecentLog(logging.Handler):
    """Keeps the last lines of the log in memory, for the web interface."""

    def __init__(self) -> None:
        super().__init__(logging.INFO)
        self._lines: deque[LogLine] = deque(maxlen=_MAX_LINES)

    def emit(self, record: logging.LogRecord) -> None:
        at = datetime.fromtimestamp(record.created, UTC)
        self._lines.append(LogLine(at, record.levelname, record.name, record.getMessage()))

    def lines(self) -> list[LogLine]:
        return list(self._lines)

    def start(self) -> None:
        logging.getLogger().addHandler(self)

    def stop(self) -> None:
        logging.getLogger().removeHandler(self)
