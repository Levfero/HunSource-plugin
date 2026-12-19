import logging
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime

from hunsource.areas.cards._fields import MEANINGS, values_of
from hunsource.areas.cards._language import parse, render, unknown_names
from hunsource.areas.cards._presets import PRESETS, Card
from hunsource.areas.cards._samples import NOW, SAMPLES
from hunsource.areas.playback import Choice
from hunsource.core.errors import InvalidRequest
from hunsource.core.log import describe
from hunsource.core.texts import Language

logger = logging.getLogger(__name__)

_MAX_NAME = 500
_MAX_DESCRIPTION = 4000


@dataclass(frozen=True, slots=True)
class Drawing:
    name: str
    description: str


_DEFAULT = PRESETS[0].card


def check(card: Card) -> None:
    """Raises `InvalidRequest` if a template cannot be understood."""
    parse(card.name)
    parse(card.description)


def draw(card: Card | None, choice: Choice, *, language: Language, favourites: Collection[str]) -> Drawing:
    try:
        return _draw(card or _DEFAULT, choice, language, favourites)
    except InvalidRequest as error:
        # It was good when it was saved, but the list has to appear even if the language has changed.
        logger.warning("Olvashatatlan kártyasablon, az alap kinézet érvényes: %s", error)
        return _draw(_DEFAULT, choice, language, favourites)
    except Exception as error:
        # A mistake of ours in a card must not leave the user without the whole list.
        logger.error("Nem rajzolható meg egy kártya: %s", describe(error))
        return Drawing("HunSource", choice.source.file.name)


def preview(
    card: Card | None, *, language: Language, favourites: Collection[str]
) -> tuple[list[Drawing], list[str], list[str]]:
    """The card with made-up results, and the fields and modifiers in it that do not exist."""
    card = card or _DEFAULT
    drawings = [_draw(card, sample, language, favourites, NOW) for sample in SAMPLES]
    known = values_of(SAMPLES[0], language=language, favourites=favourites, now=NOW)
    unknown = [unknown_names(parse(template), known) for template in (card.name, card.description)]
    names, modifiers = (
        list(dict.fromkeys([*first, *second])) for first, second in zip(*unknown, strict=True)
    )
    return drawings, names, modifiers


def fields(language: Language) -> list[tuple[str, str, str]]:
    """The name, the meaning and an example of every field worth using."""
    values = [
        {
            name.lower(): value
            for name, value in values_of(s, language=language, favourites=(), now=NOW).items()
        }
        for s in SAMPLES
    ]
    return [
        (
            name,
            meaning.to(language),
            next(filter(None, (render(parse(f"{{{name}}}"), v) for v in values)), ""),
        )
        for name, meaning in MEANINGS.items()
    ]


def _draw(
    card: Card, choice: Choice, language: Language, favourites: Collection[str], now: datetime | None = None
) -> Drawing:
    found = values_of(choice, language=language, favourites=favourites, now=now)
    values = {name.lower(): value for name, value in found.items()}
    name, description = (render(parse(template), values) for template in (card.name, card.description))
    return Drawing(name[:_MAX_NAME], description[:_MAX_DESCRIPTION])
