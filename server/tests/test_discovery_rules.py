import pytest

from hunsource.areas.discovery import Episode, MediaRequest, Quality, Source
from hunsource.areas.discovery._names import parse_numbering, parse_quality
from hunsource.areas.discovery._steps import merge_duplicates, rank, select_file
from hunsource.areas.engine import Torrent, TorrentFile


@pytest.mark.parametrize(
    ("name", "season", "episodes"),
    [
        ("Sorozat.S01E05.1080p.mkv", 1, [5]),
        ("sorozat_s02e10_hun.mkv", 2, [10]),
        ("Sorozat.S01E05-E07.mkv", 1, [5, 6, 7]),
        ("Sorozat 1x05.avi", 1, [5]),
        ("Sorozat 2. évad 3. rész.mkv", 2, [3]),
        ("Sorozat.S03.1080p", 3, []),
        ("Sorozat Season 4", 4, []),
        ("[Csapat] Anime - 05 [1080p].mkv", None, [5]),
        ("Anime - 1089v2 (720p).mkv", None, [1089]),
        ("07 - Valami.mkv", None, [7]),
        ("Film.2024.1080p.BluRay.x264.mkv", None, []),
        ("Sorozat.1999-2000.S01.1080p", 1, []),
    ],
)
def test_numbering(name, season, episodes):
    numbering = parse_numbering(name)
    assert (numbering.season, list(numbering.episodes)) == (season, episodes)


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        (["Film.2024.2160p.UHD.BluRay.DV.HDR10+.HUN.mkv"], Quality(2160, True, "BluRay", True)),
        (["Film.720p.WEB-DL.mkv"], Quality(720, False, "WEB-DL", False)),
        (["01.mkv", "Film_1080p_WEBRip_magyar"], Quality(1080, False, "WEBRip", True)),
        (["Film.4K.Remux.mkv"], Quality(2160, False, "Remux", False)),
        (["Huncutka.mkv"], Quality(None, False, None, False)),
    ],
)
def test_quality(names, expected):
    assert parse_quality(*names) == expected


def torrent(name: str, *paths: str, info_hash: str = "a") -> Torrent:
    files = tuple(TorrentFile(i, path, 1000 + i, 0) for i, path in enumerate(paths))
    return Torrent(info_hash, name, 1024, files, data=b"")


@pytest.mark.parametrize(
    ("pack", "episode", "expected"),
    [
        (torrent("S", "S/S01/01.mkv", "S/S02/01.mkv"), Episode(2, 1), "S/S02/01.mkv"),
        (torrent("Anime.S02", "Anime/05.mkv", "Anime/06.mkv"), Episode(2, 6), "Anime/06.mkv"),
        (torrent("Anime", "Anime/05.mkv", "Anime/06.mkv"), Episode(2, 6), None),
        (torrent("Sorozat.S01E04.1080p", "abc.mkv"), Episode(1, 4), "abc.mkv"),
        (torrent("Sorozat.S01", "Sorozat.S01E04.sample.mkv"), Episode(1, 4), None),
    ],
)
def test_episode_selection(pack, episode, expected):
    file = select_file(pack, MediaRequest("tt1234567", episode))
    assert (file.path if file else None) == expected


def source(tracker: str, info_hash: str, seeders: int, resolution: int, hungarian: bool) -> Source:
    content = torrent("x", "x.mkv", info_hash=info_hash)
    quality = Quality(resolution, False, None, hungarian)
    return Source(tracker, "1", (tracker,), content, content.files[0], seeders, quality)


def test_same_torrent_from_two_trackers_is_one_result():
    merged = merge_duplicates([source("a", "x", 2, 720, True), source("b", "x", 3, 720, True)])
    assert [(item.trackers, item.seeders) for item in merged] == [(("a", "b"), 5)]


def test_ranking_prefers_playable_then_hungarian_then_sharper():
    best = source("a", "1", 1, 1080, True)
    smaller = source("a", "2", 9, 720, True)
    foreign = source("a", "3", 99, 2160, False)
    dead = source("a", "4", 0, 2160, True)
    assert rank([dead, foreign, smaller, best]) == [best, smaller, foreign, dead]
