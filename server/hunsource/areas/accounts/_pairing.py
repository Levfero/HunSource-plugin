"""Logging in on a device without a keyboard: it shows a short code, and the user types it in here."""

import secrets
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from hunsource.core.clock import utc_now
from hunsource.core.errors import NotFound, TooMany

_LIFETIME = timedelta(minutes=10)
_MAX_WAITING = 50
_FREE_ATTEMPTS = 10
_ATTEMPT_SECONDS = 60


@dataclass(slots=True)
class Pairing:
    device_code: str  # only the device knows it
    user_code: str  # four digits, shown on the device
    expires_at: datetime
    user_id: str | None = None  # who has approved it


class Pairings:
    """Only in memory: after a restart the device simply shows a new code."""

    def __init__(self) -> None:
        self._waiting: dict[str, Pairing] = {}
        self._attempts: dict[str, list[float]] = {}  # wrong codes, by user

    def start(self) -> Pairing:
        self._forget_expired()
        if len(self._waiting) >= _MAX_WAITING:
            raise TooMany("Túl sok eszköz vár párosításra, próbáld pár perc múlva.")
        taken = {pairing.user_code for pairing in self._waiting.values()}
        code = next(
            code for code in iter(lambda: f"{secrets.randbelow(10_000):04d}", "") if code not in taken
        )
        pairing = Pairing(str(uuid.uuid4()), code, utc_now() + _LIFETIME)
        self._waiting[pairing.device_code] = pairing
        return pairing

    def find(self, device_code: str) -> Pairing | None:
        """None if it has expired, or never existed."""
        self._forget_expired()
        return self._waiting.get(device_code)

    def approve(self, user_code: str, user_id: str) -> None:
        """The device with this code may act for the user from now on."""
        self._forget_expired()
        now = time.monotonic()
        recent = [at for at in self._attempts.get(user_id, []) if now - at < _ATTEMPT_SECONDS]
        if len(recent) >= _FREE_ATTEMPTS:
            raise TooMany("Túl sok hibás kód, várj egy percet.")
        for pairing in self._waiting.values():
            if pairing.user_code == user_code and pairing.user_id in (None, user_id):
                pairing.user_id = user_id
                self._attempts.pop(user_id, None)
                return
        self._attempts[user_id] = [*recent, now]
        raise NotFound("Nincs ilyen kód, vagy már lejárt.")

    def _forget_expired(self) -> None:
        now = utc_now()
        self._waiting = {code: pairing for code, pairing in self._waiting.items() if pairing.expires_at > now}
