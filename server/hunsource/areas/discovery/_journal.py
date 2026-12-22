"""What the log tells about a search: what was asked, what it was taken for, and what was found."""

from collections import Counter
from collections.abc import Iterable, Sequence

from hunsource.areas.discovery._model import Findings, TrackerHit
from hunsource.areas.metadata import Media, MediaId
from hunsource.core.texts import Text

_MAX_LENGTH = 120


def asked(media_id: MediaId) -> str:
    """E.g. `imdb tt0988824 1x5`."""
    number = "" if media_id.episode is None else f" {_number(media_id.season, media_id.episode)}"
    return f"{media_id.catalog} {media_id.id}{number}"


def understood(media: Media, title: str | None) -> str:
    """The identifiers and numbers that the search goes on with, and what they belong to."""
    parts = ["IMDb: " + (", ".join(media.imdb_ids) or "nincs")]
    if title:
        parts.append(f"cím: {title}")
    if media.episodes:
        parts.append(
            "rész: " + ", ".join(_number(episode.season, episode.number) for episode in media.episodes)
        )
    if media.episode_title:
        parts.append(f"részcím: {media.episode_title[:_MAX_LENGTH]}")
    return "; ".join(parts)


def answers(names: Iterable[tuple[str, str]], hits: Sequence[TrackerHit], problems: Iterable[Text]) -> str:
    """How many torrents each tracker gave; `names` are their identifiers and names."""
    counts = Counter(hit.tracker_id for hit in hits)
    found = [f"{name} {counts[tracker_id]}" for tracker_id, name in dict.fromkeys(names)]
    return " ".join([", ".join(found), *(f"({problem})" for problem in problems)])


def result(findings: Findings) -> str:
    text = f"{len(findings.sources)} lejátszható"
    if findings.sources:
        text += f", az első: {findings.sources[0].file.name[:_MAX_LENGTH]}"
    return "; ".join([text, *map(str, findings.problems)])


def _number(season: int | None, episode: int) -> str:
    return str(episode) if season is None else f"{season}x{episode}"
