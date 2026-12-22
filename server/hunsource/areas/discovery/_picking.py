"""Picks the video of a movie or an episode from the files of a torrent."""

import re
from collections.abc import Iterable

from hunsource.areas.discovery._model import ListedEpisode
from hunsource.areas.discovery._names import is_video
from hunsource.areas.discovery._numbering import (
    FINAL_SEASON,
    Numbering,
    is_extra,
    is_pre_or_post_session,
    is_sample,
    parse_file_numbering,
    parse_numbering,
    parse_session,
)
from hunsource.areas.discovery._titles import plain
from hunsource.areas.engine import Torrent, TorrentFile
from hunsource.areas.metadata import Entry, Episode, Media

_NO_MATCH, _BY_ABSOLUTE_NUMBER, _BY_SEASON = 0, 1, 2
_LONGEST_SEASON = 100  # of a series that is also counted from its beginning, i.e. an anime
_OVA = re.compile(r"\b(?:ova|oad|oav)s?(?![a-z])")
_EVENT_PREFIX = re.compile(r"^(.+?)\s*\([^)]+\)\s*$")
# Hungarian stems for English Grand Prix country names when neither date nor round number is given.
_EVENT_ALIASES = {
    "australia": ("ausztral",),
    "austria": ("osztrak",),
    "azerbaijan": ("azeri", "azerbajdzsan"),
    "belgium": ("belga",),
    "canada": ("kanada",),
    "catalunya": ("katalon",),
    "china": ("kinai",),
    "great": ("brit", "angol", "nagy"),
    "britain": ("brit", "angol", "britannia"),
    "hungary": ("magyar",),
    "italy": ("olasz",),
    "mexico": ("mexiko",),
    "netherlands": ("holland",),
    "qatar": ("katar",),
    "saudi": ("szaud",),
    "singapore": ("szingapur",),
    "spain": ("spanyol",),
    "united": ("usa", "amerikai"),
    "states": ("usa", "amerikai"),
}


def list_episodes(torrent: Torrent) -> tuple[ListedEpisode, ...]:
    """Every episode in order, for choosing one without knowing the series. Empty if it is a movie."""
    nothing_known = Media(())
    by_name = parse_numbering(torrent.name)
    found: dict[tuple[int, int], ListedEpisode] = {}
    for file in _videos(torrent):
        if is_extra(_folders(file), file.name):
            continue
        own = parse_file_numbering(file.name)
        numbers = own.episodes or _folder_episodes(file)
        if numbers and by_name.round_number is None:
            seasons = (own.season, _folder_season(file, nothing_known), by_name.season, 1)
            season = next(season for season in seasons if season is not None)
            key = (max(season, 1), numbers[0])
            listed = ListedEpisode(*key, file, aired=own.aired)
        elif (round_num := own.round_number or by_name.round_number) is not None:
            season = own.season or by_name.season or 1
            key = (max(season, 1), round_num)
            listed = ListedEpisode(*key, file)
        elif (aired := own.aired or by_name.aired) is not None:
            key = (aired.year, aired.month * 100 + aired.day)
            listed = ListedEpisode(*key, file, aired=aired)
        else:
            continue
        if key not in found or file.size > found[key].file.size:
            found[key] = listed
    # A number in the name of a single video may be part of the title, e.g. "Ocean's 8".
    if len(found) < 2 and by_name.season is None and by_name.aired is None and by_name.round_number is None:
        return ()
    return tuple(listed for _, listed in sorted(found.items(), key=lambda item: item[0]))


def largest_video(torrent: Torrent) -> TorrentFile | None:
    return max(_videos(torrent), key=lambda file: file.size, default=None)


def _videos(torrent: Torrent) -> list[TorrentFile]:
    return [f for f in torrent.files if f.size > 0 and is_video(f.name) and not is_sample(f.path)]


def pick_file(torrent: Torrent, media: Media) -> TorrentFile | None:
    videos = _videos(torrent)
    if not media.episodes:
        return max(videos, key=lambda file: file.size, default=None)
    wants_special = media.episodes[0].season == 0
    if not wants_special:
        videos = [file for file in videos if not is_extra(_folders(file), file.name)]
    many_seasons = _has_many_seasons(videos, media)
    matches = {file: _match(torrent, file, media, many_seasons) for file in videos}
    best = max(matches.values(), default=_NO_MATCH)
    if best == _NO_MATCH:
        if len(videos) == 1 and _matches_torrent(torrent, media):
            return videos[0]
        return None
    return max((file for file in videos if matches[file] == best), key=lambda file: file.size)


def may_contain(name: str, media: Media, *, whole_season: bool = False) -> bool:
    """Whether the name of a torrent leaves open that the episode is in it. Only a guess, before opening it.

    With `whole_season` any episode of the same season will do.
    """
    numbering = parse_numbering(name)
    if not media.episodes or numbering.aired is not None or numbering.round_number is not None:
        return True
    if not numbering.seasons and not numbering.episodes:
        return True
    if numbering.counts_specials:
        return media.episodes[0].season == 0
    seasons = {_season(numbering, media)} if numbering.season is not None else set(numbering.seasons)
    return any(
        (not seasons or episode.season is None or episode.season in seasons)
        and (whole_season or not numbering.episodes or episode.number in numbering.episodes)
        for episode in media.episodes
    )


def files_of_episode(torrent: Torrent, files: Iterable[TorrentFile], media: Media) -> list[TorrentFile]:
    """Those that are about the same episode, for files that are not videos, e.g. subtitles.

    None for a movie: among several videos nothing tells which file belongs to it.
    """
    if not media.episodes:
        return []
    many_seasons = _has_many_seasons(torrent.files, media)
    return [file for file in files if _match(torrent, file, media, many_seasons) != _NO_MATCH]


def next_episode(torrent: Torrent, video: TorrentFile) -> tuple[TorrentFile, Media] | None:
    """The video that follows this one in the same torrent."""
    nothing_known = Media(())
    own = parse_file_numbering(video.name)
    episodes = own.episodes or _folder_episodes(video)
    season = _season(own, nothing_known)
    if season is None:
        season = _folder_season(video, nothing_known)
    if season is None:
        season = _season(parse_numbering(torrent.name), nothing_known)
    if not episodes or season == 0:
        return None
    candidates = [Episode(season or 1, max(episodes) + 1)]
    if season is not None and season != FINAL_SEASON:
        candidates.append(Episode(season + 1, 1))
    for candidate in candidates:
        media = Media((), episodes=(candidate,))
        following = pick_file(torrent, media)
        if following is not None and following != video:
            return following, media
    return None


def _has_many_seasons(files: Iterable[TorrentFile], media: Media) -> bool:
    return len({season for file in files if (season := _folder_season(file, media))}) > 1


def _match(torrent: Torrent, file: TorrentFile, media: Media, many_seasons: bool) -> int:
    own = parse_file_numbering(file.name)
    by_torrent = parse_numbering(torrent.name)
    episodes = own.episodes or _folder_episodes(file)
    own_season = _season(own, media)
    folder_season = _folder_season(file, media)
    if folder_season is None:
        folder_season = _season(by_torrent, media)
    season = own_season if own_season is not None else folder_season
    is_counted = own.counts_specials or (own_season is None and is_extra(_folders(file), ""))
    if is_counted and media.episodes[0].season == 0:
        wanted = _special_numbers(f"{torrent.name} {file.path}", media)
        return _BY_SEASON if wanted & set(episodes) else _NO_MATCH
    # Numbering without a season (e.g. a single-season anime) can only mean season 1.
    assumed = 1 if season is None else season
    wanted = {episode.number for episode in media.episodes if episode.season == assumed}
    if wanted & set(episodes):
        return _BY_SEASON
    if season and wanted & {number - season * 100 for number in episodes}:
        return _BY_ABSOLUTE_NUMBER  # "105" in the folder of season 1 is its fifth episode
    # A number from the beginning of the series. Where the season is given, numbers start again in each.
    wanted_season = media.episodes[0].season
    starts_again = (
        own_season is not None
        or folder_season == 0
        or (folder_season is not None and many_seasons)
        or (folder_season == wanted_season and folder_season != 1)
    )
    counted_on = _absolute_numbers(torrent, media) & set(episodes)
    if starts_again and season:
        # "One Piece S18" with files from 747: no season has that many episodes, so these do not start again.
        counted_on = {
            number
            for number in counted_on
            if number > _LONGEST_SEASON and (own_season is not None or number // 100 != season)
        }
    elif starts_again:
        counted_on = set()  # the specials
    if counted_on:
        return _BY_ABSOLUTE_NUMBER
    return _match_event(torrent, file, own, by_torrent, episodes, media)


def _match_event(
    torrent: Torrent,
    file: TorrentFile,
    own: Numbering,
    by_torrent: Numbering,
    episodes: tuple[int, ...],
    media: Media,
) -> int:
    """Matches dated broadcasts (YYYY.MM.DD), motorsport rounds (2026.R21 / 2026x21) and named events."""
    # A file with a number of its own is that episode, even if another one was aired on the same day.
    has_number = bool(episodes) and not media.episodes[0].is_by_year
    aired = None if has_number else own.aired or by_torrent.aired
    if media.round_number is None and (media.aired is None or aired is None):
        return _NO_MATCH  # most files of ordinary series: the slower steps below could not match either
    round_num = own.round_number or by_torrent.round_number
    wanted_session = parse_session(media.episode_title) if media.episode_title else None
    if wanted_session is not None and is_pre_or_post_session(file.name):
        return _NO_MATCH
    found_session = parse_session(file.name) or parse_session(torrent.name)
    if media.aired is not None and aired is not None:
        diff = abs((aired - media.aired).days)
        if wanted_session is None:
            return _BY_SEASON if diff == 0 else _NO_MATCH
        if _sessions_match(wanted_session, found_session) and diff <= 1:
            return _BY_SEASON if diff == 0 else _BY_ABSOLUTE_NUMBER
    if media.round_number is not None and round_num == media.round_number:
        year = own.season or by_torrent.season
        wanted_seasons = {episode.season for episode in media.episodes if episode.season is not None}
        if year in wanted_seasons and _sessions_match(wanted_session, found_session):
            return _BY_SEASON
    if (
        media.round_number is not None
        and aired is None
        and round_num is None
        and _matches_event_name(torrent.name, file.name, media, wanted_session, found_session)
    ):
        return _BY_ABSOLUTE_NUMBER
    return _NO_MATCH


def _matches_event_name(
    torrent_name: str,
    file_name: str,
    media: Media,
    wanted_session: str | None,
    found_session: str | None,
) -> bool:
    """For racing uploads without a date or round number, e.g. 'Forma.1.2026.Las.Vegasi.Nagydij.Verseny'."""
    if not media.episode_title or not _sessions_match(wanted_session, found_session):
        return False
    if not (found := _EVENT_PREFIX.match(media.episode_title)):
        return False
    event_words = plain(found[1]).split()
    if not event_words:
        return False
    words = plain(f"{torrent_name} {file_name}").split()
    wanted_years = {str(episode.season) for episode in media.episodes if episode.season is not None}
    if not (wanted_years & set(words)):
        return False
    return all(
        any(word.startswith(stem) for stem in (token, *_EVENT_ALIASES.get(token, ())) for word in words)
        for token in event_words
    )


def _sessions_match(wanted: str | None, found: str | None) -> bool:
    if wanted is None:
        return True
    if found == wanted:
        return True
    # Sprint weekends only have a single practice session ("Practice"), which uploaders often label FP1.
    return {wanted, found} == {"practice", "practice_1"}


def _matches_torrent(torrent: Torrent, media: Media) -> bool:
    """For a torrent with a single video whose file name says nothing."""
    numbering = parse_numbering(torrent.name)
    if numbering.counts_specials:
        return bool(_special_numbers(torrent.name, media) & set(numbering.episodes))
    season = _season(numbering, media)
    assumed = 1 if season is None else season
    numbers = {episode.number for episode in media.episodes if episode.season == assumed}
    if season is None:
        numbers |= _absolute_numbers(torrent, media)
    return bool(numbers & set(numbering.episodes))


def _absolute_numbers(torrent: Torrent, media: Media) -> set[int]:
    numbers = {episode.number for episode in media.episodes if episode.season is None}
    # Numbers within an anime entry start again in each, so the torrent has to name that entry.
    if media.entry and _names_entry(torrent.name, media.entry):
        numbers.add(media.entry.number)
    return numbers


def _special_numbers(name: str, media: Media) -> set[int]:
    """Which one it may be of the specials that are counted on their own, e.g. "OVA 2".

    IMDb counts every special of a series together, so the first OVA may be S00E07 there.
    """
    on_imdb = {episode.number for episode in media.episodes if episode.season == 0}
    if not on_imdb or media.entry is None:
        return on_imdb
    if _names_entry(name, media.entry):
        return {media.entry.number}
    return on_imdb & {media.entry.number}  # it may be of another entry, unless both numbers agree


def _names_entry(name: str, entry: Entry) -> bool:
    name = _with_one_word_for_ova(name)
    return any(_with_one_word_for_ova(title) in name for title in entry.titles)


def _with_one_word_for_ova(name: str) -> str:
    """The words of the name between spaces; "OAD01" is the same as "OVA 01"."""
    return f" {' '.join(_OVA.sub(' ova ', plain(name)).split())} "


def _season(numbering: Numbering, media: Media) -> int | None:
    if numbering.season == FINAL_SEASON:
        return media.last_season if media.last_season is not None else FINAL_SEASON
    return numbering.season


def _folder_season(file: TorrentFile, media: Media) -> int | None:
    """The season given by the nearest folder that gives one."""
    if is_extra(_folders(file), ""):
        return 0
    seasons = (_season(parse_numbering(folder), media) for folder in reversed(_folders(file)))
    return next((season for season in seasons if season is not None), None)


def _folder_episodes(file: TorrentFile) -> tuple[int, ...]:
    """For a file without a number in a folder of its own, e.g. `Title.S01E02/video.mkv`."""
    folders = _folders(file)
    return parse_numbering(folders[-1]).episodes if folders else ()


def _folders(file: TorrentFile) -> list[str]:
    return file.path.split("/")[:-1]
