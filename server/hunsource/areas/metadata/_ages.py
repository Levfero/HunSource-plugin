"""Age ratings: from which age a movie or a series is meant to be watched."""

import re
from collections.abc import Iterable, Mapping

# The Hungarian rating counts. Without one, the rating of the country with the most similar system.
_COUNTRIES = ("HU", "DE", "NL", "FR", "GB", "US")
# Nobody can set this as a limit: pornography and the like.
ADULTS_ONLY = 21
# Where the mark does not contain the age. The two kinds of PG are advice for parents of children under 8.
_MARKS = {
    **dict.fromkeys(("KN", "Children", "AL", "TP", "U", "G", "TV-Y", "TV-G"), 0),
    **dict.fromkeys(("PG", "TV-PG"), 8),
    **dict.fromkeys(("R", "TV-MA"), 17),
    **dict.fromkeys(("X", "R18"), ADULTS_ONLY),
}


def age_of(ratings: Mapping[str, Iterable[str]]) -> int | None:
    """The age behind the marks of the countries; none if no country that we understand has rated it."""
    for country in _COUNTRIES:
        ages = [age for mark in ratings.get(country, ()) if (age := _age(mark)) is not None]
        if ages:
            return max(ages)  # a shorter version may have a milder rating
    return None


def _age(mark: str) -> int | None:
    if mark in _MARKS:
        return _MARKS[mark]
    number = re.search(r"\d{1,2}", mark)  # 12, 12A, PG-13, TV-14
    return int(number[0]) if number else None
