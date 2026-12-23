"""The words of a name, for comparing it with others."""

import re
import unicodedata


def without_accents(text: str) -> str:
    """In lower case."""
    letters = unicodedata.normalize("NFD", text.lower())
    return "".join(letter for letter in letters if not unicodedata.combining(letter))


def words(text: str) -> str:
    """In lower case, without accents and punctuation, separated by single spaces."""
    return " ".join(re.findall(r"[^\W_]+", without_accents(text)))
