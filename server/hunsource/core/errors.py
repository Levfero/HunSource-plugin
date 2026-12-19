"""The areas' errors. Turning them into HTTP responses is the adapters' job."""


class AppError(Exception):
    """An expected error. Its text may be shown to the user, so it must not contain secrets."""


class InvalidRequest(AppError):
    """The request is understood but cannot be fulfilled like this."""


class NotAllowed(AppError):
    """Missing or invalid authentication."""


class Forbidden(AppError):
    """The user is known, but may not do this."""


class NotFound(AppError):
    """The requested thing does not exist."""


class NeedsConfirmation(AppError):
    """It can be done, but has a consequence that the user has to accept first."""


class TooMany(AppError):
    """More at the same time than what is allowed."""


class Unavailable(AppError):
    """A temporary failure; worth trying again later."""
