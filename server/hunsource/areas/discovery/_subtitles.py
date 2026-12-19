"""Finds the Hungarian subtitle files that belong to a video of the same torrent."""

import re

from hunsource.areas.discovery._model import Subtitle
from hunsource.areas.discovery._names import is_video
from hunsource.areas.discovery._numbering import is_extra, is_sample
from hunsource.areas.discovery._picking import files_of_episode, next_episode
from hunsource.areas.engine import Torrent, TorrentFile
from hunsource.areas.metadata import Media

SUBTITLE_EXTENSIONS = (".srt", ".ass", ".ssa", ".vtt")

_HUNGARIAN = re.compile(r"(?:^|[^a-z])(?:hun|hu|hungarian|magyar|hunsub)(?:[^a-z]|$)")
_OTHER_LANGUAGE = re.compile(
    r"(?:^|[^a-z])(?:eng?sub|eng(?:lish)?|ger(?:man)?|deutsch|fr[ae]|fren(?:ch)?|francais|spa(?:nish)?|espanol"
    r"|ita(?:lian)?|italiano|rus(?:sian)?|jpn|jap(?:anese)?|por(?:tuguese)?|pol(?:ish)?|cze(?:ch)?|ces"
    r"|slo(?:vak)?|chi(?:nese)?|zho|kor(?:ean)?|ro(?:m(?:anian)?|n)|rum|ara(?:bic)?|tur(?:kish)?)(?:[^a-z]|$)"
    # Two letters may be a word of the title, so they only count between separators that are not spaces.
    r"|[._\-\[](?:en|de|fr|es|it|ru|ja|pt|pl|cz|sk|zh|ko|ro)[._\-\]]"
)


def find_subtitles(
    torrent: Torrent, video: TorrentFile, media: Media, *, assume_hungarian: bool
) -> tuple[Subtitle, ...]:
    """`assume_hungarian` decides about files that do not tell their language."""
    found = [
        file
        for file in _belonging_to(torrent, video, media)
        if _is_hungarian(file, torrent.name, assume_hungarian)
    ]
    subtitles = [Subtitle(file, forced="forced" in file.path.lower()) for file in found]
    return tuple(sorted(subtitles, key=lambda subtitle: (subtitle.forced, subtitle.file.index)))


def following_episode(torrent: Torrent, video: TorrentFile) -> list[TorrentFile]:
    """The video of the next episode in the same torrent and its subtitles; empty if there is none."""
    if (found := next_episode(torrent, video)) is None:
        return []
    following, media = found
    subtitles = find_subtitles(torrent, following, media, assume_hungarian=True)
    return [following, *(subtitle.file for subtitle in subtitles)]


def _belonging_to(torrent: Torrent, video: TorrentFile, media: Media) -> list[TorrentFile]:
    files = [f for f in torrent.files if f.size > 0 and f.name.lower().endswith(SUBTITLE_EXTENSIONS)]
    if not (media.episodes and media.episodes[0].season == 0):
        files = [file for file in files if not is_extra(file.path.split("/")[:-1], file.name)]
    if sum(is_video(file.name) and not is_sample(file.path) for file in torrent.files) == 1:
        return files
    stem = _stem(video)
    named_after_video = [
        file for file in files if re.match(re.escape(stem) + r"(?:[ ._\-\[(]|$)", _stem(file))
    ]
    if named_after_video:
        return named_after_video
    return files_of_episode(torrent, files, media)


def _stem(file: TorrentFile) -> str:
    return file.name.rpartition(".")[0].lower()


def _is_hungarian(file: TorrentFile, torrent_name: str, assume_hungarian: bool) -> bool:
    """The file's name is the most reliable, then its folders from the inside out."""
    for name in reversed(file.path.lower().split("/")):
        if _HUNGARIAN.search(name):
            return True
        if _OTHER_LANGUAGE.search(name):
            return False
    return assume_hungarian or _HUNGARIAN.search(torrent_name.lower()) is not None
