"""What can be done with a value in the template of a card."""

from collections.abc import Callable

type Value = bool | int | str | list[str] | None
type _Arguments = list[str]

_MAX_LENGTH = 2000  # repeated replacements could make a text of any length

# Flag, code and the names that may stand in a template, in either language.
LANGUAGES = {
    "hun": ("🇭🇺", "HU", ("Magyar", "Hungarian")),
    "eng": ("🇬🇧", "EN", ("Angol", "English")),
    "jpn": ("🇯🇵", "JA", ("Japán", "Japanese")),
    "kor": ("🇰🇷", "KO", ("Koreai", "Korean")),
    "ger": ("🇩🇪", "DE", ("Német", "German")),
    "fre": ("🇫🇷", "FR", ("Francia", "French")),
    "spa": ("🇪🇸", "ES", ("Spanyol", "Spanish")),
    "ita": ("🇮🇹", "IT", ("Olasz", "Italian")),
}
_BY_NAME = {
    name.casefold(): (flag, code)
    for identifier, (flag, code, names) in LANGUAGES.items()
    for name in (identifier, code, *names)
}
_SMALL_CAPITALS = str.maketrans(
    "abcdefghijklmnopqrstuvwyzABCDEFGHIJKLMNOPQRSTUVWYZ", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡʏᴢ" * 2
)
_SUBSCRIPT = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
_SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def has_value(value: Value) -> bool:
    return value is not None and value != "" and value != []


def shown(value: Value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return ", ".join(value) if isinstance(value, list) else str(value)


def modify(value: Value, name: str, arguments: _Arguments) -> Value:
    """A modifier that does not exist, or does not fit the value, leaves nothing to show."""
    if comparison := COMPARISONS.get(name):
        return comparison(value, arguments)
    if name == "default":
        return value if has_value(value) else shown(list(arguments[:1]))
    if value is None:
        return None
    if name == "string":
        return shown(value)
    try:
        if isinstance(value, list):
            if change := _FOR_LISTS.get(name):
                return change(value, arguments)
            # What can be done with a text can be done with each of several texts.
            if for_each := _FOR_TEXTS.get(name):
                return [str(for_each(item, arguments)) for item in value]
        elif isinstance(value, str):
            if change := _FOR_TEXTS.get(name):
                changed = change(value, arguments)
                return changed[:_MAX_LENGTH] if isinstance(changed, str) else changed
        elif not isinstance(value, bool) and (change := _FOR_NUMBERS.get(name)):
            return change(value, arguments)
    except (IndexError, ValueError):  # arguments are missing or cannot be used
        return None
    return None


# --- texts ---


def _replace(text: str, arguments: _Arguments) -> str:
    return text.replace(arguments[0], arguments[1]) if arguments[0] else text


def _remove(text: str, arguments: _Arguments) -> str:
    for argument in arguments:
        text = text.replace(argument, "")
    return text


def _truncate(text: str, arguments: _Arguments) -> str:
    length = max(int(arguments[0]), 0)
    return text if len(text) <= length else text[:length].rstrip() + "…"


def _translate(text: str, arguments: _Arguments) -> str:
    return text.translate({ord(old): new for old, new in zip(*arguments[:2], strict=False)})


def _language(text: str, place: int) -> str:
    known = _BY_NAME.get(text.casefold())
    return known[place] if known else text


_FOR_TEXTS: dict[str, Callable[[str, _Arguments], Value]] = {
    "upper": lambda text, _: text.upper(),
    "lower": lambda text, _: text.lower(),
    "title": lambda text, _: " ".join(word.capitalize() for word in text.split(" ")),
    "trim": lambda text, arguments: text.strip(arguments[0] if arguments else None),
    "smallcaps": lambda text, _: text.translate(_SMALL_CAPITALS),
    "subscript": lambda text, _: text.translate(_SUBSCRIPT),
    "superscript": lambda text, _: text.translate(_SUPERSCRIPT),
    "translate": _translate,
    "replace": _replace,
    "remove": _remove,
    "truncate": _truncate,
    "length": lambda text, _: len(text),
    "reverse": lambda text, _: text[::-1],
    "languagecode": lambda text, _: _language(text, 1),
    "languageemoji": lambda text, _: _language(text, 0),
}


# --- lists ---


def _is_among(item: str, texts: _Arguments) -> bool:
    return item.casefold() in {text.casefold() for text in texts}


def _unique(items: list[str]) -> list[str]:
    return list({item.casefold(): item for item in reversed(items)}.values())[::-1]


def _slice(items: list[str], arguments: _Arguments) -> list[str]:
    start, *end = (int(argument) for argument in arguments)
    return items[start : end[0] if end else None]


_FOR_LISTS: dict[str, Callable[[list[str], _Arguments], Value]] = {
    "join": lambda items, arguments: (arguments[0] if arguments else ", ").join(items),
    "keep": lambda items, arguments: [item for item in items if _is_among(item, arguments)],
    "remove": lambda items, arguments: [item for item in items if not _is_among(item, arguments)],
    "replace": lambda items, arguments: [
        arguments[1] if _is_among(item, arguments[:1]) else item for item in items
    ],
    "unique": lambda items, _: _unique(items),
    "slice": _slice,
    "length": lambda items, _: len(items),
    "first": lambda items, _: items[0],
    "last": lambda items, _: items[-1],
    "sort": lambda items, _: sorted(items, key=str.casefold),
    "rsort": lambda items, _: sorted(items, key=str.casefold, reverse=True),
    "lsort": lambda items, _: sorted(items),
    "reverse": lambda items, _: items[::-1],
}


# --- numbers ---


def _bytes(base: int, digits: Callable[[float], int]) -> Callable[[int, _Arguments], str]:
    units = ("B", "KB", "MB", "GB", "TB") if base == 1000 else ("B", "KiB", "MiB", "GiB", "TiB")

    def show(size: int, _: _Arguments) -> str:
        amount, unit = float(size), 0
        while amount >= base and unit < len(units) - 1:
            amount, unit = amount / base, unit + 1
        text = f"{amount:.{digits(amount) if unit else 0}f}"
        return f"{text.rstrip('0').rstrip('.') if '.' in text else text} {units[unit]}"

    return show


def _three_digits(amount: float) -> int:
    """Decimals so that there are three digits in all, e.g. 8.68 and 33.6."""
    return 2 if amount < 10 else 1 if amount < 100 else 0


_FOR_NUMBERS: dict[str, Callable[[int, _Arguments], Value]] = {
    name + suffix: _bytes(base, digits)
    for name, digits in (("bytes", lambda _: 2), ("sbytes", _three_digits), ("rbytes", lambda _: 0))
    for suffix, base in (("", 1000), ("10", 1000), ("2", 1024))
}


# --- conditions ---


def _texts(value: Value) -> list[str]:
    texts = value if isinstance(value, list) else [shown(value)] if has_value(value) else []
    return [text.casefold() for text in texts]


def _compared(test: Callable[[float, float], bool]) -> Callable[[Value, _Arguments], bool]:
    def compare(value: Value, arguments: _Arguments) -> bool:
        if isinstance(value, bool | list) or value is None:
            return False
        try:
            return test(float(value), float(arguments[0]))
        except ValueError:
            return False

    return compare


def _edge(place: int, test: Callable[[str, str], bool]) -> Callable[[Value, _Arguments], bool]:
    def compare(value: Value, arguments: _Arguments) -> bool:
        texts, wanted = _texts(value), arguments[0].casefold()
        return bool(texts) and (texts[place] == wanted if isinstance(value, list) else test(texts[0], wanted))

    return compare


COMPARISONS: dict[str, Callable[[Value, _Arguments], bool]] = {
    "istrue": lambda value, _: value is True,
    "isfalse": lambda value, _: value is False,
    "exists": lambda value, _: has_value(value),
    "in": lambda value, arguments: any(_is_among(text, arguments) for text in _texts(value)),
    "=": lambda value, arguments: shown(value).casefold() == arguments[0].casefold(),
    "~": lambda value, arguments: any(arguments[0].casefold() in text for text in _texts(value)),
    "$": _edge(0, str.startswith),
    "^": _edge(-1, str.endswith),
    ">": _compared(lambda left, right: left > right),
    "<": _compared(lambda left, right: left < right),
    ">=": _compared(lambda left, right: left >= right),
    "<=": _compared(lambda left, right: left <= right),
}

# These only make sense for what nobody tells us, such as the length of the video or the list of its tracks.
_FOR_MISSING_VALUES = {
    *("bitrate", "sbitrate", "rbitrate", "time", "date", "star", "pstar", "where", "pluck", "each")
}
MODIFIERS = frozenset({"default", "string", *_FOR_TEXTS, *_FOR_LISTS, *_FOR_NUMBERS, *_FOR_MISSING_VALUES})
