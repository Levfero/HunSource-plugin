import pytest

from hunsource.areas.discovery import Quality, Source
from hunsource.areas.discovery._names import parse_quality
from hunsource.areas.discovery._steps import merge_duplicates, rank
from hunsource.areas.engine import TorrentFile


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        (
            ["Film.2024.2160p.UHD.BluRay.DV.HDR10+.HUN.mkv"],
            Quality(2160, True, "BluRay", ("hun",), dolby_vision=True),
        ),
        (["Film.720p.WEB-DL.mkv"], Quality(720, False, "WEB-DL")),
        (["01.mkv", "Film_1080p_WEBRip_magyar"], Quality(1080, False, "WEBRip", ("hun",))),
        (["Film.4K.Remux.mkv"], Quality(2160, False, "Remux")),
        (["Anime.HUN.JAP.1080p.mkv"], Quality(1080, False, None, ("hun", "jpn"))),
        # Many anime releases give the size of the picture, which may be cropped.
        (["My Neighbor Totoro (BDRemux 1920x1080 AVC)"], Quality(1080, False, "Remux", codec="x264")),
        (["Anime [1280x692].mkv"], Quality(720, False, None)),
        (["Film_3840x1600_HDR"], Quality(2160, True, None)),
        (["Anime 640x480"], Quality(480, False, None)),
        (["Film.1080p.1280x720.mkv"], Quality(1080, False, None)),
        (["Huncutka.mkv"], Quality(None, False, None)),
    ],
)
def test_quality(names, expected):
    assert parse_quality(*names) == expected


def source(tracker: str, info_hash: str, seeders: int, resolution: int, hungarian: bool) -> Source:
    quality = Quality(resolution, False, None, ("hun",) if hungarian else ())
    return Source(tracker, "1", (tracker,), info_hash, TorrentFile(0, "x.mkv", 1000, 0), seeders, quality)


def test_same_torrent_from_two_trackers_is_one_result():
    merged = merge_duplicates([source("a", "x", 2, 720, True), source("b", "x", 3, 720, True)])
    assert [(item.trackers, item.seeders) for item in merged] == [(("a", "b"), 5)]


def test_ranking_prefers_playable_then_hungarian_then_sharper():
    best = source("a", "1", 1, 1080, True)
    smaller = source("a", "2", 9, 720, True)
    foreign = source("a", "3", 99, 2160, False)
    dead = source("a", "4", 0, 2160, True)
    assert rank([dead, foreign, smaller, best]) == [best, smaller, foreign, dead]
