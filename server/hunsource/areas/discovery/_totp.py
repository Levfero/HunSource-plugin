"""Time-based one-time codes for two-factor login (RFC 6238)."""

import base64
import hmac
import time

from hunsource.core.errors import InvalidRequest

_STEP_SECONDS = 30


def one_time_code(secret: str, now: float | None = None) -> str:
    """The six-digit code that an authenticator app would show for this secret."""
    secret = secret.replace(" ", "").upper()
    try:
        key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    except ValueError as error:
        raise InvalidRequest("A kétlépcsős azonosítás titkos kulcsa hibás.") from error
    step = int(time.time() if now is None else now) // _STEP_SECONDS
    digest = hmac.digest(key, step.to_bytes(8), "sha1")
    offset = digest[-1] & 0x0F
    number = int.from_bytes(digest[offset : offset + 4]) & 0x7FFFFFFF
    return f"{number % 1_000_000:06}"
