"""Naplózás. Kulcs, token és teljes URL nem kerülhet naplóba."""

import logging


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # Ezek minden kérés teljes URL-jét kiírnák, amelyben jelszó vagy kulcs is lehet.
    for name in ("httpx2", "httpcore2", "uvicorn.access"):
        logging.getLogger(name).setLevel(logging.WARNING)


def describe(error: BaseException) -> str:
    """Hiba leírása naplóhoz: csak a típusa, mert a szövegében URL vagy bejelentkezési adat lehet."""
    cause = error.__cause__
    return type(error).__name__ + (f" < {type(cause).__name__}" if cause else "")
