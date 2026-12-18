"""A területek hibái. A HTTP-válaszra fordításuk az adapterek dolga."""


class AppError(Exception):
    """Várt hiba; a szövege megmutatható a felhasználónak, ezért titkot nem tartalmazhat."""


class InvalidRequest(AppError):
    """A kérés értelmezhető, de nem teljesíthető így."""


class NotAllowed(AppError):
    """Hiányzó vagy érvénytelen azonosítás."""


class NotFound(AppError):
    """A kért dolog nem létezik."""


class Unavailable(AppError):
    """Átmeneti hiba, később érdemes újrapróbálni."""
