"""Texts in the language of whoever reads them.

The code contains every text in Hungarian, and that is also what the log gets. A text remembers what it was
made of, so it can still be translated where it is shown: only there is it known who is asking.
"""

from typing import Literal, Self

from hunsource.core.english import ENGLISH

type Language = Literal["hu", "en"]

# A new language needs its own dictionary here, and its code above. What is missing is shown in Hungarian.
_TRANSLATIONS: dict[str, dict[str, str]] = {"en": ENGLISH}


class Text(str):
    """An ordinary Hungarian string, made of a template and the values in it."""

    _template: str
    _values: dict[str, object]

    def __new__(cls, template: str, /, **values: object) -> Self:
        text = super().__new__(cls, _filled(template, values))
        text._template = template
        text._values = values
        return text

    def to(self, language: Language) -> str:
        template = _TRANSLATIONS.get(language, {}).get(self._template, self._template)
        values = {
            name: value.to(language) if isinstance(value, Text) else value
            for name, value in self._values.items()
        }
        return _filled(template, values)


def _filled(template: str, values: dict[str, object]) -> str:
    return template.format(**values) if values else template
