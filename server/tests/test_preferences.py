"""The stream list in the user's own order."""

import pytest
from pydantic import ValidationError

from hunsource.areas.discovery import Findings, Quality, Source
from hunsource.areas.engine import TorrentFile
from hunsource.areas.preferences import Preferences, arrange
from tests.swarm import torrent_file

MOVIE = "tt1234567"


def source(name: str, resolution: int | None, *audio: str, seeders: int = 10, gib: float = 1, **quality):
    tracker = quality.pop("tracker", "ncore")
    details = Quality(resolution, quality.pop("hdr", False), quality.pop("source", None), audio, **quality)
    return Source(
        tracker, name, ("nCore",), name, TorrentFile(0, name, int(gib * 1024**3), 0), seeders, details
    )


SOURCES = [
    source("4k", 2160, "eng", seeders=90, gib=60, hdr=True, source="Remux"),
    source("1080 hun", 1080, "hun", seeders=5, gib=8, source="BluRay"),
    source("1080 jpn", 1080, "jpn", "eng", seeders=50, gib=4, source="WEB-DL"),
    source("dvd", 480, "hun", seeders=70, source="DVD"),
    source("ismeretlen", None, seeders=20),
    source("halott", 2160, "hun", seeders=0),
]
EVERYTHING = {item.torrent_id for item in SOURCES}


@pytest.mark.parametrize(
    ("preferences", "expected"),
    [
        ({}, ["4k", "dvd", "1080 jpn", "ismeretlen", "1080 hun", "halott"]),
        (
            {"order": ["language", "resolution", "seeders"]},
            ["1080 hun", "dvd", "4k", "1080 jpn", "ismeretlen", "halott"],
        ),
        (
            {"order": ["language", "resolution"], "languages": ["jpn", "hun"]},
            ["1080 jpn", "1080 hun", "dvd", "4k", "ismeretlen", "halott"],
        ),
        (
            {"order": ["language", "resolution"], "languages": []},
            ["4k", "1080 hun", "1080 jpn", "dvd", "ismeretlen", "halott"],
        ),
        (
            {"order": ["resolution", "seeders", "language"], "resolutions": [1080, 2160, 480]},
            ["1080 jpn", "1080 hun", "4k", "dvd", "ismeretlen", "halott"],
        ),
    ],
)
def test_order(preferences, expected):
    arranged = arrange(Findings(tuple(SOURCES), ()), Preferences(**preferences))
    assert [item.torrent_id for item in arranged.sources] == expected


@pytest.mark.parametrize(
    ("preferences", "expected"),
    [
        ({"order": ["seeders", "resolution"]}, ["4k", "halott"]),  # both in the cloud, so equal in seeders
        ({"order": ["cloud", "resolution"], "resolutions": [480, 1080, 2160]}, ["4k", "halott"]),
        ({"order": ["seeders", "resolution"], "min_seeders": 1000}, ["4k", "halott"]),
    ],
)
def test_what_is_in_the_cloud_needs_no_seeders(preferences, expected):
    hashes = {item.info_hash for item in SOURCES if item.torrent_id in expected}
    arranged = arrange(Findings(tuple(SOURCES), ()), Preferences(**preferences), hashes)
    assert sorted(item.torrent_id for item in arranged.sources[:2]) == expected
    if "min_seeders" in preferences:
        assert len(arranged.sources) == 2


MORE = [
    source("web", 1080, seeders=1, source="WEB-DL", sound="DD+", tracker="huntorrent"),
    source("remux dv", 1080, seeders=2, source="Remux", hdr=True, dolby_vision=True, sound="TrueHD"),
    source("bluray hdr", 1080, seeders=3, source="BluRay", hdr=True, sound="Atmos", tracker="majomparade"),
    source("3d", 1080, seeders=4, is_3d=True),
]


@pytest.mark.parametrize(
    ("preferences", "expected"),
    [
        ({"order": ["source"]}, ["remux dv", "bluray hdr", "web", "3d"]),
        ({"order": ["source"], "sources": ["WEB-DL"]}, ["web", "remux dv", "bluray hdr", "3d"]),
        ({"order": ["picture", "seeders"]}, ["remux dv", "bluray hdr", "3d", "web"]),
        ({"order": ["picture"], "pictures": ["SDR", "HDR"]}, ["web", "3d", "bluray hdr", "remux dv"]),
        ({"order": ["sound"]}, ["bluray hdr", "remux dv", "web", "3d"]),
        (
            {"order": ["tracker", "seeders"], "trackers": ["majomparade", "huntorrent"]},
            ["bluray hdr", "web", "3d", "remux dv"],
        ),
        ({"order": ["seeders"], "hide_3d": True}, ["bluray hdr", "remux dv", "web"]),
    ],
)
def test_order_by_the_other_criteria(preferences, expected):
    arranged = arrange(Findings(tuple(MORE), ()), Preferences(**{"hide_3d": False, **preferences}))
    assert [item.torrent_id for item in arranged.sources] == expected


def test_defaults_hide_cam_and_3d_and_do_not_borrow_subtitles():
    defaults = Preferences()
    assert defaults.hidden_sources == ("CAM",)
    assert defaults.hide_3d is True
    assert defaults.borrow_subtitles is False


@pytest.mark.parametrize(
    ("preferences", "hidden"),
    [
        ({"resolutions": [1080]}, {"4k", "dvd", "halott"}),  # an unknown resolution is not hidden
        ({"hidden_sources": ["DVD", "Remux"]}, {"4k", "dvd"}),
        ({"hide_hdr": True}, {"4k"}),
        ({"min_seeders": 1}, {"halott"}),
        ({"max_size_gb": 8}, {"4k"}),
    ],
)
def test_exclusions(preferences, hidden):
    arranged = arrange(Findings(tuple(SOURCES), ()), Preferences(**preferences))
    assert {item.torrent_id for item in arranged.sources} == EVERYTHING - hidden


@pytest.mark.parametrize(
    "wrong",
    [
        {"order": []},
        {"order": ["language", "nincs"]},
        {"pictures": ["8K"]},
        {"order": ["language", "language", "seeders"]},
        {"resolutions": [1080, 1080]},
        {"resolutions": [1234]},
        {"max_size_gb": 0},
    ],
)
def test_impossible_preferences_are_refused(wrong):
    with pytest.raises(ValidationError):
        Preferences(**wrong)


def test_list_follows_the_preferences_of_the_user(run_server, ncore):
    ncore.add("1", torrent_file("Film.1080p.HUN", ["a.1080p.hun.mkv"]), imdb_id=MOVIE)
    ncore.add("2", torrent_file("Film.720p", ["b.720p.mkv"]), imdb_id=MOVIE, seeders=100)
    with run_server() as server:

        def names() -> list[str]:
            return [stream["name"].splitlines()[0] for stream in server.streams("movie", MOVIE)]

        assert names() == ["🟢 HD", "🔵 Full HD"]
        server.prefer(order=("language", "resolution", "seeders"))
        assert names() == ["🔵 Full HD", "🟢 HD"]
        server.prefer(resolutions=(720,))
        assert names() == ["🟢 HD"]
        server.prefer(resolutions=(480,))
        (notice,) = server.streams("movie", MOVIE)
        assert "2 találatot elrejtik" in notice["description"]
        server.api_key = server.call(server.services.accounts.create, "bela").api_key
        assert names() == ["🟢 HD", "🔵 Full HD"]


def test_unreadable_stored_preferences_fall_back_to_the_defaults(run_server, ncore):
    ncore.add("1", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=MOVIE)
    with run_server() as server:
        server.prefer(min_seeders=500)
        assert len(server.streams("movie", MOVIE)) == 1
        assert "url" not in server.streams("movie", MOVIE)[0]

        def damage(session) -> None:
            session.connection().exec_driver_sql("UPDATE preferences SET value = '{\"order\": 5}'")

        server.call(server.services.db.run, damage)
        assert server.streams("movie", MOVIE)[0]["name"].splitlines()[0] == "🔵 Full HD"
