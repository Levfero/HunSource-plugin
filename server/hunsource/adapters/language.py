"""The language of the web interface. The texts in the players follow the user's preferences instead."""

from typing import Annotated

from fastapi import Depends, Request

from hunsource.core.texts import Language, Text

_HEADER = "X-Language"


def language_of(request: Request) -> Language:
    """Only our own pages tell it. `Accept-Language` does not count: nobody has chosen that for us."""
    return "en" if request.headers.get(_HEADER) == "en" else "hu"


def in_language(text: Text | None, language: Language) -> str | None:
    return text.to(language) if text else None


ShownLanguage = Annotated[Language, Depends(language_of)]
