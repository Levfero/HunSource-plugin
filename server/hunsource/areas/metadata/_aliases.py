"""Series with two IMDb entries (e.g. original vs. international anime, or Formula 1).

Trackers use either, so both have to be searched. The anime list comes from StremHU Source.
"""

_PAIRS = [
    ("tt0121220", "tt0214341"),  # Dragon Ball Z
    ("tt0133290", "tt0214340"),  # Dragon Ball
    ("tt0140739", "tt0280249"),  # Dragon Ball GT
    ("tt0103533", "tt0214361"),  # Sailor Moon
    ("tt0168366", "tt0176385"),  # Pokémon
    ("tt0283732", "tt0286386"),  # Yu-Gi-Oh!
    ("tt0210423", "tt0227907"),  # Digimon Adventure
    ("tt0366085", "tt0380131"),  # Shaman King
    ("tt0115341", "tt0348924"),  # Rurouni Kenshin
    ("tt0409591", "tt0371408"),  # Naruto
    ("tt0434665", "tt0831290"),  # Bleach
    ("tt0877057", "tt1049513"),  # Death Note
    ("tt6758316", "tt1540109"),  # Formula 1 / Formula 1: BBC Sport
]
_OTHER = dict(_PAIRS) | {second: first for first, second in _PAIRS}


def with_alias(imdb_id: str) -> tuple[str, ...]:
    """The identifier, followed by the series' other one if it has any."""
    other = _OTHER.get(imdb_id)
    return (imdb_id, other) if other else (imdb_id,)
