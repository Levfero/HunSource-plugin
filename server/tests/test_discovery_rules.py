import pytest

from hunsource.areas.discovery import Quality, Source
from hunsource.areas.discovery._names import parse_quality
from hunsource.areas.discovery._steps import merge_duplicates, rank
from hunsource.areas.engine import Torrent, TorrentFile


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
