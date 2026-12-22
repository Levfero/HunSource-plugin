"""Reads season and episode numbers from the names of files, folders and torrents."""

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from functools import lru_cache

# "The Final Season": which one that is depends on the series.
FINAL_SEASON = -1

_MAX_RANGE = 250

# Numbers that have nothing to do with episodes.
_NOISE = re.compile(
    r"\[[0-9a-f]{8}\]"  # checksum
    r"|\b\d{3,4} ?x ?\d{3,4}\b|\d{3,4}[pi]\b|\b(?:4k|8k)\b"  # picture size
    r"|\b[xh] ?26[45]\b|\b\d{1,2} ?-?bits?\b"
    r"|\b(?:ddp?|dd\+|e?ac3|aac|dts|flac|truehd|opus|atmos|lpcm) ?\d(?: \d)?\b|\bma \d \d\b|\b[257] [01]\b"
)
_AIR_DATE = re.compile(r"\b((?:19|20)\d{2})[ -](0[1-9]|1[0-2])[ -](0[1-9]|[12]\d|3[01])\b")
_YEAR_ROUND = re.compile(r"\b((?:19|20)\d{2})(?:[ -]+r|x)0*([1-9]\d?)\b")
_YEARS = re.compile(r"\b(?:19|20)\d{2}(?: ?- ?(?:19|20)\d{2})?\b")
_EXTENSION = re.compile(r"\.[a-z][a-z0-9]{1,6}$")

# Season and episode together; the groups are season, first episode, last episode.
_EXACT = [
    re.compile(pattern)
    for pattern in (
        r"\bs(\d{1,2})[ -]*e(\d{1,4})(?:(?: ?-? ?e|-)(\d{1,4}))?\b",
        r"\b(\d{1,2})x(\d{1,3})(?:-x?(\d{1,3}))?\b",
        r"\bseason (\d{1,2})[ ,-]*(?:episode|ep|e) ?(\d{1,4})(?:-(\d{1,4}))?\b",
        r"\b(\d{1,2}) *[ée]vad[ ,-]*(?!(?:19|20)\d\d\b)(\d{1,4})(?:-(\d{1,4}))?\b",
        r"\b(\d{1,2}) *[ée]vad\b.*?\b(\d{1,4})(?:-(\d{1,4}))? *r[ée]sz",
        r"\br([2-9])[ -]+(?:e|ep|episode)? ?(\d{1,4})()\b",
        r"\b(\d{1,2})(?:st|nd|rd|th) season[ -]+(?:e|ep|episode)? ?(\d{1,4})()\b",
    )
]
_SPECIAL = re.compile(r"\b(?:oad|ova|oav|sp|specials?|extras?) ?-? ?(\d{1,3})\b")

_FINAL = re.compile(r"\bfinal season\b")
_SEASONS = re.compile(
    r"\b(?:seasons? ?|s)(\d{1,2}(?: ?(?:-|to|,|&|\+|and| ) ?(?:seasons? ?|s)\d{1,2}|-\d{1,2})*)\b"
    r"|\b(\d{1,2}(?: ?- ?\d{1,2})?) *[ée]vad"
    r"|\b(\d{1,2})(?:st|nd|rd|th) season\b"
    r"|(?<!\d{4} )\br([2-9])\b(?! (?:dvd|line|xvid|cam|ts)\b)"
)
# "01. Title", "02 - Title": the numbered folders of a collection.
_NUMBERED_FOLDER = re.compile(r"^(?:0([1-9])|([1-9]\d?)(?=\.))[ ._-]+\D")

# An episode on its own; the groups are first and last episode.
_EPISODE = [
    re.compile(pattern)
    for pattern in (
        r"\b(?:e|ep|episode) ?(\d{1,4})(?:(?: ?-? ?(?:e|ep)|-)(\d{1,4}))?\b",
        r"\b(\d{1,4})(?: ?- ?(\d{1,4}))? *r[ée]sz",
        r"\b(\d{1,4})-(\d{1,4})\b",
        # The usual anime notation: "Title - 05 [1080p]", "Title - 05v2"
        r" - ?(?:e|ep|episode)? ?(\d{1,4})(?:v\d)?()(?= |$|\[|\()",
    )
]
_BRACKETS = re.compile(r"\[[^\]]*\]|\([^)]*\)")
_NUMBER = re.compile(r"\b(\d{1,4})(?:v\d)?\b")

_PRE_POST_SESSION = re.compile(
    r"\b(?:pre|post)\s*(?:race|qualifying|quali|sprint|session|show)\b|\b(?:buildup|analysis|podium|highlights?)\b"
)
_SESSIONS = (
    ("sprint_qualifying", re.compile(r"\bsprint\s*(?:qualifying|quali|shootout|idomero|ido)\b")),
    ("sprint", re.compile(r"\bsprint(?:futam|verseny)?\b")),
    ("qualifying", re.compile(r"\b(?:qualifying|quali|idomero|ido)\b")),
    (
        "practice_1",
        re.compile(
            r"\b(?:practice\s*1|fp\s*1|1\s*(?:(?:szabad)?edzes|szab)|(?:(?:szabad)?edzes|szab)\s*1)\b"
        ),
    ),
    (
        "practice_2",
        re.compile(
            r"\b(?:practice\s*2|fp\s*2|2\s*(?:(?:szabad)?edzes|szab)|(?:(?:szabad)?edzes|szab)\s*2)\b"
        ),
    ),
    (
        "practice_3",
        re.compile(
            r"\b(?:practice\s*3|fp\s*3|3\s*(?:(?:szabad)?edzes|szab)|(?:(?:szabad)?edzes|szab)\s*3)\b"
        ),
    ),
    ("practice", re.compile(r"\b(?:practice|szabadedzes|edzes|szab)\b")),
    ("race", re.compile(r"\b(?:race|futam|verseny|ver|grand\s+prix)\b")),
)


@dataclass(frozen=True, slots=True)
class Numbering:
    seasons: tuple[int, ...] = ()  # empty if the name does not tell
    episodes: tuple[int, ...] = ()
    aired: date | None = None  # YYYY.MM.DD in dated shows and sport broadcasts
    round_number: int | None = None  # e.g. 2026.R21 or 2026x21
    counts_specials: bool = False  # "OVA 2": the second one, which S00E02 may not be

    @property
    def season(self) -> int | None:
        """The season, if the name is about a single one."""
        return self.seasons[0] if len(self.seasons) == 1 else None


@lru_cache(maxsize=16384)
def parse_numbering(name: str) -> Numbering:
    """What a torrent's or folder's name says about its contents."""
    numbering = _parse(_plain(name))
    if not numbering.seasons and (found := _NUMBERED_FOLDER.match(name.strip())):
        return Numbering((int(found[1] or found[2]),), numbering.episodes)
    return numbering


@lru_cache(maxsize=16384)
def parse_file_numbering(name: str) -> Numbering:
    """What a file's name says. A number on its own also counts as an episode here."""
    text = _plain(_EXTENSION.sub("", name.lower()))
    numbering = _parse(text)
    if numbering.episodes or numbering.aired is not None or numbering.round_number is not None:
        return numbering
    text = _BRACKETS.sub(" ", _without_seasons(text)).strip()
    numbers: list[str] = _NUMBER.findall(text)
    if not numbers:
        return numbering
    # Titles may contain numbers too: one at the very beginning or with a leading zero is more certain.
    leading = re.match(r"\d{1,3}(?= |$)", text)
    padded = [number for number in numbers if number.startswith("0")]
    chosen = leading[0] if leading else padded[-1] if padded else numbers[-1]
    return Numbering(numbering.seasons, (int(chosen),))


@lru_cache(maxsize=16384)
def parse_session(text: str) -> str | None:
    """The racing session named in a title or file name, e.g. 'race', 'qualifying', 'practice_2'."""
    words = _ascii_words(_EXTENSION.sub("", text))
    if _PRE_POST_SESSION.search(words):
        return None
    return next((kind for kind, pattern in _SESSIONS if pattern.search(words)), None)


def is_pre_or_post_session(name: str) -> bool:
    """Buildup, analysis, podium or highlights that belong beside a race, not instead of it."""
    return bool(_PRE_POST_SESSION.search(_ascii_words(_EXTENSION.sub("", name))))


def _ascii_words(text: str) -> str:
    letters = unicodedata.normalize("NFD", text.lower())
    stripped = "".join(letter for letter in letters if not unicodedata.combining(letter))
    return " ".join(re.findall(r"[^\W_]+", stripped))


def _parse(text: str) -> Numbering:
    # Brackets rarely have to be removed, and that is slow.
    aired = _air_date(_BRACKETS.sub(" ", text)) if _AIR_DATE.search(text) else None
    for pattern in _EXACT:
        if found := pattern.search(text):
            return Numbering((int(found[1]),), _range(found[2], found[3]), aired=aired)
    if found := _SPECIAL.search(text):
        return Numbering((0,), (int(found[1]),), aired=aired, counts_specials=True)
    without_date = _AIR_DATE.sub(" ", text) if aired is not None else text
    if (found := _YEAR_ROUND.search(without_date)) and parse_session(text) is not None:
        return Numbering((int(found[1]),), aired=aired, round_number=int(found[2]))
    seasons = _seasons(without_date)
    episodes = _episodes(_without_seasons(without_date))
    if seasons or episodes:
        return Numbering(seasons, episodes, aired=aired)
    if aired is not None:
        return Numbering(aired=aired)
    return Numbering()


def _air_date(text: str) -> date | None:
    if not (found := _AIR_DATE.search(text)):
        return None
    try:
        return date(int(found[1]), int(found[2]), int(found[3]))
    except ValueError:
        return None


def _without_seasons(text: str) -> str:
    return _YEARS.sub(" ", _SEASONS.sub(" ", _FINAL.sub(" ", text)))


def _plain(name: str) -> str:
    text = re.sub(r"[ ._\u2013\u2014]+", lambda found: _separator(found[0]), name.lower())
    return _NOISE.sub(" ", text).strip()


def _separator(text: str) -> str:
    """Dots and underscores stand for spaces; long dashes for hyphens."""
    return " - " if re.search("[\u2013\u2014]", text) else " "


def _range(first: str, last: str | None) -> tuple[int, ...]:
    start, end = int(first), int(last or first)
    return tuple(range(start, end + 1)) if start <= end <= start + _MAX_RANGE else (start,)


def _seasons(text: str) -> tuple[int, ...]:
    if _FINAL.search(text):
        return (FINAL_SEASON,)
    found: set[int] = set()
    for match in _SEASONS.finditer(text):
        part = next(group for group in match.groups() if group)
        numbers = [int(number) for number in re.findall(r"\d+", part)]
        is_range = len(numbers) == 2 and re.search(r"-|to", part) is not None
        found.update(range(numbers[0], numbers[1] + 1) if is_range else numbers)
    return tuple(sorted(found))


def _episodes(text: str) -> tuple[int, ...]:
    for pattern in _EPISODE:
        if found := pattern.search(text):
            return _range(found[1], found[2])
    return ()


# --- What is not an episode ---

_EXTRA_WORDS = (
    r"extras?|extrák|specials?|különkiadás(?:ok)?|bonus(?:es)?|bónusz(?:ok)?|featurettes?|kisfilmek?"
    r"|behind[ ._-]?the[ ._-]?scenes|deleted[ ._-]?scenes|trailers?|előzetes(?:ek)?|soundtracks?|ost"
    r"|nc(?:ed|op)\d*|creditless|samples?|minta|(?:bd|dvd)?[ ._-]?men[uü]|sp|oav|oad|ova"
)
_SEASON_WORD = r"(?:s\d{1,2}|season[ ._-]?\d{1,2})"
_EXTRA_FOLDER = re.compile(
    rf"(?:\d{{1,2}}[ ._-]+)?(?:{_EXTRA_WORDS})|{_SEASON_WORD}[ ._-]+(?:{_EXTRA_WORDS})"
    rf"|(?:{_EXTRA_WORDS})[ ._-]+{_SEASON_WORD}",
    re.IGNORECASE,
)
_EXTRA_FILE = re.compile(
    r"(?:^|[ ._\[(-])(?:(?:extras?|sp|specials?|oav|ova|oad)[ ._-]?\d+|nc(?:ed|op)\d*|creditless)"
    r"(?:[ ._\])-]|\.\w+$)",
    re.IGNORECASE,
)
# These may also be words of a title ("The Menu"), so they only count at the end of the name.
_SAMPLE_OR_MENU = re.compile(
    r"(?:^|[ ._\[(-])(?:sample|trailer|men[uü])(?:[ ._-]?\d{1,2})?[ \])]*\.\w+$|^sample\b", re.IGNORECASE
)
_SAMPLE_FOLDER = re.compile(r"samples?|minta", re.IGNORECASE)
_EXACT_EPISODE = re.compile(r"(?:^|[^a-z0-9])s\d{1,2}[ ._-]?e\d{1,4}(?!\d)", re.IGNORECASE)


def is_sample(path: str) -> bool:
    """A sample, trailer or disc menu. Outside a folder of samples, never one with an exact episode number."""
    *folders, file_name = path.split("/")
    if any(_SAMPLE_FOLDER.fullmatch(folder) for folder in folders):
        return True
    return bool(_SAMPLE_OR_MENU.search(file_name)) and not _EXACT_EPISODE.search(file_name)


def is_extra(folders: Iterable[str], file_name: str) -> bool:
    """Openings, interviews, special episodes: anything that is not part of a regular season."""
    in_extras = any(_EXTRA_FOLDER.fullmatch(folder.strip(" [](){}_-")) for folder in folders)
    return in_extras or bool(_EXTRA_FILE.search(file_name))
