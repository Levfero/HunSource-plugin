"""Password hashing, and slowing down those who keep guessing."""

import hashlib
import hmac
import secrets
import time

from hunsource.core.errors import InvalidRequest, NotAllowed

_MIN_LENGTH = 8
_MAX_LENGTH = 200
_COST, _BLOCK, _PARALLEL = 2**15, 8, 1

_FREE_ATTEMPTS = 5
_PAUSE_SECONDS = 30
_MAX_REMEMBERED = 1000


def hash_password(password: str) -> str:
    if not _MIN_LENGTH <= len(password) <= _MAX_LENGTH:
        raise InvalidRequest("A jelszó legalább {count} karakter legyen.", count=_MIN_LENGTH)
    salt = secrets.token_hex(16)
    return f"{_COST}${salt}${_digest(password, salt, _COST)}"


def matches(password: str, password_hash: str | None) -> bool:
    """Takes as long for an unknown user as for a known one, so it does not reveal who exists."""
    cost, salt, expected = (password_hash or f"{_COST}$-$-").split("$")
    return hmac.compare_digest(_digest(password[:_MAX_LENGTH], salt, int(cost)), expected)


def _digest(password: str, salt: str, cost: int) -> str:
    memory = 2 * 128 * cost * _BLOCK
    return hashlib.scrypt(
        password.encode(), salt=salt.encode(), n=cost, r=_BLOCK, p=_PARALLEL, maxmem=memory
    ).hex()


class Guesses:
    """After a few wrong passwords the same name has to wait a little."""

    def __init__(self) -> None:
        self._failures: dict[str, tuple[int, float]] = {}

    def check(self, name: str) -> None:
        count, last = self._failures.get(name, (0, 0.0))
        if count >= _FREE_ATTEMPTS and time.monotonic() - last < _PAUSE_SECONDS:
            raise NotAllowed("Túl sok hibás próbálkozás, várj fél percet.")

    def failed(self, name: str) -> None:
        count, _ = self._failures.pop(name, (0, 0.0))
        self._failures[name] = (count + 1, time.monotonic())
        while len(self._failures) > _MAX_REMEMBERED:
            del self._failures[next(iter(self._failures))]

    def succeeded(self, name: str) -> None:
        self._failures.pop(name, None)
