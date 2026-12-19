"""Logging. What the console shows is also kept in a file and in memory, for the web interface.

Keys, tokens and full URLs must never be logged. Our own lines are written with this in mind; what other
packages write, and the errors that nobody expected, are cleaned here.
"""

import json
import logging
import re
import sqlite3
import traceback
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import TracebackType
from typing import Self

_MAX_LINES = 5000
_MAX_BYTES = 2 * 1024 * 1024  # of one file; there are two of them
_OWN = "hunsource"
# The text of these only tells about the program, never about what it was working with.
_HARMLESS = (
    *(TypeError, AttributeError, NameError, UnboundLocalError, IndexError, ZeroDivisionError),
    *(RecursionError, NotImplementedError, sqlite3.OperationalError),
)
_ADDRESS = re.compile(r"(https?://)(?:[^\s/@]*@)?([^\s/?#'\"]+)[^\s'\"]*")
_NAMED = re.compile(r"(?i)\b([\w-]*(?:key|token|secret|passw|cookie|authorization)[\w-]*\W{1,4})[^\s,;'\"]+")
_LONG = re.compile(r"[\w-]{20,}")
_PLACE = re.compile(r'\s+File "')
_ERROR = re.compile(r"^([A-Za-z_][\w.]*): .*")


def configure_logging() -> None:
    console = logging.StreamHandler()
    console.setFormatter(_ConsoleFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[console])
    logging.captureWarnings(True)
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
    text: str  # an unexpected error continues in further lines: where it happened


class RecentLog(logging.Handler):
    """Keeps the last lines of the log, also from before the last start. Listens while it is entered."""

    def __init__(self, folder: Path) -> None:
        super().__init__(logging.INFO)
        self.setFormatter(_Formatter())
        self._path = folder / "hunsource.log"
        self._lines: deque[LogLine] = deque(maxlen=_MAX_LINES)
        self._file: RotatingFileHandler | None = None

    def __enter__(self) -> Self:
        self._lines.extend(self._stored())
        logging.getLogger().addHandler(self)
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._file = RotatingFileHandler(self._path, maxBytes=_MAX_BYTES, backupCount=1, encoding="utf-8")
        except OSError as error:
            # A full disk must not keep the server from starting.
            logging.getLogger(__name__).warning("A napló nem menthető fájlba: %s", describe(error))
        else:
            self._file.setFormatter(_StoredFormatter())
        return self

    def __exit__(
        self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None
    ) -> None:
        logging.getLogger().removeHandler(self)
        if self._file:
            self._file.close()

    def emit(self, record: logging.LogRecord) -> None:
        self._lines.append(_line(record, self.format(record)))
        if self._file:
            self._file.handle(record)

    def lines(self, limit: int, *, only_problems: bool = False, search: str = "") -> list[LogLine]:
        """The last ones of those that match, the newest at the end."""
        wanted = search.casefold()
        found: list[LogLine] = []
        for line in reversed(self._lines.copy()):
            if only_problems and line.level == "INFO":
                continue
            if wanted in line.text.casefold() or wanted in line.origin.casefold():
                found.append(line)
                if len(found) == limit:
                    break
        return found[::-1]

    def _stored(self) -> list[LogLine]:
        found: list[LogLine] = []
        for path in (self._path.with_name(f"{self._path.name}.1"), self._path):
            try:
                rows = path.read_text("utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for row in rows[-_MAX_LINES:]:
                try:
                    at, level, origin, text = json.loads(row)
                    found.append(LogLine(datetime.fromisoformat(at), str(level), str(origin), str(text)))
                except (ValueError, TypeError):  # e.g. the last line before a power failure
                    continue
        return found


class _Formatter(logging.Formatter):
    """Makes sure that nothing secret gets out, whoever has written it."""

    def format(self, record: logging.LogRecord) -> str:
        text = record.getMessage().strip()
        if record.name.partition(".")[0] != _OWN:
            text = _clean(text)
        if record.exc_info and (error := record.exc_info[1]):
            text = "\n".join([text, *_explain(error)])
        return text


class _ConsoleFormatter(_Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return f"{self.formatTime(record)} {record.levelname} {record.name}: {super().format(record)}"


class _StoredFormatter(_Formatter):
    def format(self, record: logging.LogRecord) -> str:
        line = _line(record, super().format(record))
        return json.dumps([line.at.isoformat(), line.level, line.origin, line.text], ensure_ascii=False)


def _clean(text: str) -> str:
    if "Traceback (most recent call last)" in text:
        # An error that was turned into text: the places stay, but only the name of the error.
        rows = [_ERROR.sub(r"\1", row) for row in text.splitlines() if _PLACE.match(row) or _ERROR.match(row)]
        text = "\n".join(rows)
    text = _NAMED.sub(r"\1…", _ADDRESS.sub(r"\1\2/…", text))
    return _LONG.sub(lambda found: "…" if any(map(str.isdigit, found[0])) else found[0], text)


def _line(record: logging.LogRecord, text: str) -> LogLine:
    return LogLine(datetime.fromtimestamp(record.created, UTC), record.levelname, record.name, text)


def _explain(error: BaseException) -> list[str]:
    """Where an unexpected error comes from: the way to it in our own code, and the place itself."""
    lines: list[str] = []
    if earlier := error.__cause__ or (None if error.__suppress_context__ else error.__context__):
        lines += [*_explain(earlier), "—"]
    frames = traceback.extract_tb(error.__traceback__)
    for frame in frames:
        path = Path(frame.filename).parts
        is_ours = _OWN in path and "site-packages" not in path
        if is_ours or frame is frames[-1]:
            place = "/".join(path[-3:])
            lines.append(f"{place}:{frame.lineno} ({frame.name}): {(frame.line or '').strip()}")
    lines.append(_name(error))
    if isinstance(error, BaseExceptionGroup):
        for part in error.exceptions:
            lines += ["—", *_explain(part)]
    return lines


def _name(error: BaseException) -> str:
    name = type(error).__name__
    if type(error) in _HARMLESS:
        return f"{name}: {error}"
    # `strerror` is like "No space left on device"; the whole text would have the name of the file too.
    return f"{name}: {error.strerror}" if isinstance(error, OSError) and error.strerror else name
