import pytest

from hunsource.areas.discovery import Quality, Source
from hunsource.areas.discovery._names import names_hungarian_subtitles, parse_quality
from hunsource.areas.discovery._steps import merge_duplicates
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
        (["Film.1080p.WEB-Rip.mkv"], Quality(1080, False, "WEBRip")),
        (["Film 1080p WEB Rip"], Quality(1080, False, "WEBRip")),
        (["Film.1080p.WEB.mkv"], Quality(1080, False, "WEB-DL")),
        (["Film.4K.Remux.mkv"], Quality(2160, False, "Remux")),
        (["Anime.HUN.JAP.1080p.mkv"], Quality(1080, False, None, ("hun", "jpn"))),
        # Many anime releases give the size of the picture, which may be cropped.
        (["My Neighbor Totoro (BDRemux 1920x1080 AVC)"], Quality(1080, False, "Remux", codec="x264")),
        (["Anime [1280x692].mkv"], Quality(720, False, None)),
        (["Film_3840x1600_HDR"], Quality(2160, True, None)),
        (["Anime 640x480"], Quality(480, False, None)),
        (["Film.1080p.1280x720.mkv"], Quality(1080, False, None)),
        (["Huncutka.mkv"], Quality(None, False, None)),
        # The title is not the source.
        (["Cam.2018.1080p.WEB-DL.mkv"], Quality(1080, False, "WEB-DL")),
        (["Madame.Web.2024.720p.DVDRip.mkv"], Quality(720, False, "DVD")),
        (["Film.CAM.2024.mkv"], Quality(None, False, "CAM")),
        # The language of the subtitles is not that of the sound.
        (["Anime.1080p.Hun.Sub.mkv"], Quality(1080, False, None)),
        (["Film 1080p magyar felirattal"], Quality(1080, False, None)),
        (["Anime.JAP.1080p.EngSub.HUN.mkv"], Quality(1080, False, None, ("hun", "jpn"))),
    ],
)
def test_quality(names, expected):
    assert parse_quality(*names) == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Naruto.Shippuden.Bonds.2008.1080p.Bluray.x264.DTS-HD.MA.HunSub-PluSUltra.mkv", True),
        ("Anime_HUN_Subs_1080p", True),
        ("Anime [Hun-Sub]", True),
        ("Film (magyar felirattal)", True),
        ("Film.magyar.feliratos.avi", True),
        ("[HorribleSubs] Naruto Shippuuden - 454 [720p].mkv", False),
        ("[Erai-raws] Boruto - 219 [720p][Multiple Subtitle].mkv", False),
        ("Film.HUN.Submarine.2010.mkv", False),
        ("Film.HUN.1080p.EngSub.mkv", False),
        ("Film.HUN.1080p.mkv", False),
    ],
)
def test_hungarian_subtitles_in_the_name(name, expected):
    assert names_hungarian_subtitles(name) is expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Film.2013.3D.1080p.BluRay.Half-SBS.x264.HUN-X", True),
        ("Film 2013 1080p H-SBS", True),
        ("Film.HSBS.1080p", True),
        ("Film.3D.HOU.1080p", True),
        ("Film.2013.1080p.3D.BluRay", True),
        ("Step.Up.3D.2010.1080p.BluRay", False),
        ("Running.Man.E100.SBS.HDTV.1080p", False),
        ("Vivre.ou.mourir.2010.1080p", False),
        ("Film.2013.1080p", False),
    ],
)
def test_3d(name, expected):
    assert parse_quality(name).is_3d is expected


def source(tracker: str, info_hash: str, seeders: int, resolution: int, hungarian: bool) -> Source:
    quality = Quality(resolution, False, None, ("hun",) if hungarian else ())
    return Source(tracker, "1", (tracker,), info_hash, TorrentFile(0, "x.mkv", 1000, 0), seeders, quality)


def test_same_torrent_from_two_trackers_is_one_result():
    merged = merge_duplicates([source("a", "x", 2, 720, True), source("b", "x", 3, 720, True)])
    assert [(item.trackers, item.seeders) for item in merged] == [(("a", "b"), 5)]
