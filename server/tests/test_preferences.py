"""The stream list in the user's own order."""

import pytest
from pydantic import ValidationError

from hunsource.areas.discovery import Findings, Quality, Source
from hunsource.areas.engine import TorrentFile
from hunsource.areas.preferences import Preferences, arrange
from tests.swarm import torrent_file

MOVIE = "tt1234567"


def source(name: str, resolution: int | None, *audio: str, seeders: int = 10, gib: float = 1, **quality):
    details = Quality(resolution, quality.get("hdr", False), quality.get("source"), audio)
    return Source(
        "ncore", name, ("nCore",), name, TorrentFile(0, name, int(gib * 1024**3), 0), seeders, details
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
        ({}, ["1080 hun", "dvd", "4k", "1080 jpn", "ismeretlen", "halott"]),
        ({"languages": ["jpn", "hun"]}, ["1080 jpn", "1080 hun", "dvd", "4k", "ismeretlen", "halott"]),
        ({"languages": []}, ["4k", "1080 jpn", "1080 hun", "dvd", "ismeretlen", "halott"]),
        (
            {"order": ["seeders", "language", "resolution"]},
            ["4k", "dvd", "1080 jpn", "ismeretlen", "1080 hun", "halott"],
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
        {"order": ["language"]},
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
            return [stream["name"] for stream in server.streams("movie", MOVIE)]

        assert names() == ["1080p", "720p"]
        server.prefer(order=("seeders", "language", "resolution"))
        assert names() == ["720p", "1080p"]
        server.prefer(resolutions=(720,))
        assert names() == ["720p"]
        server.prefer(resolutions=(480,))
        (notice,) = server.streams("movie", MOVIE)
        assert "2 találatot elrejtik" in notice["description"]
        server.api_key = server.call(server.services.accounts.create, "bela").api_key
        assert names() == ["1080p", "720p"]


def test_unreadable_stored_preferences_fall_back_to_the_defaults(run_server, ncore):
    ncore.add("1", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=MOVIE)
    with run_server() as server:
        server.prefer(min_seeders=500)
        assert len(server.streams("movie", MOVIE)) == 1
        assert "url" not in server.streams("movie", MOVIE)[0]

        def damage(session) -> None:
            session.connection().exec_driver_sql("UPDATE preferences SET value = '{\"order\": 5}'")

        server.call(server.services.db.run, damage)
        assert server.streams("movie", MOVIE)[0]["name"] == "1080p"
