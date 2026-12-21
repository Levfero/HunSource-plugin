"""What the viewer sees in the list, and in which order."""

import asyncio
import time

import httpx2 as httpx
import pytest

from hunsource.areas.discovery._tracks import Tracks, parse_tracks
from hunsource.core.cache import Cache
from tests.swarm import PIECE, Swarm, torrent_file

MOVIE = "tt1234567"

MEDIAINFO = """
General
Unique ID : 190787360723944789816512595930752695673
Language : Korean

Video #1
Language : Japanese

Audio #1
Format : FLAC
Title : [FLAC 2.0]
Language : Japanese

Audio #2
Language : English

Text #1
Language : English
"""
MEDIAINFO_HU = """
Általános
Formátum : Matroska

Hang #1
Nyelv : japán

Hang #2
Cím : Magyar szinkron 5.1

Szöveg #1
Nyelv..........: magyar
"""
DESCRIPTION = """<span style="x">Hangsáv</span>: Japán 2.0 FLAC<br/>
<b>Feliratok</b>: Angol (Coalgirls), Magyar (CoolTeam Anime)<br>Kellemes sz&oacute;rakozást!"""


@pytest.mark.parametrize(
    ("details", "audio", "subtitles"),
    [
        (MEDIAINFO, ("eng", "jpn"), ("eng",)),
        (MEDIAINFO_HU, ("hun", "jpn"), ("hun",)),
        (DESCRIPTION, ("jpn",), ("hun", "eng")),
        (f"{MEDIAINFO}\n{DESCRIPTION}", ("eng", "jpn"), ("hun", "eng")),
        ("<div>Audio: English DTS-HD</div><div>Subtitles: none</div>", ("eng",), ()),
        ("Egy magyar férfi és egy angol nő története.\nNyelv: magyar", (), ()),
        ("", (), ()),
    ],
)
def test_languages_in_the_details(details, audio, subtitles):
    assert parse_tracks(details) == Tracks(audio, subtitles)


def titles(streams: list[dict]) -> list[str]:
    return [stream["name"].splitlines()[1] for stream in streams]


def test_actual_languages_replace_the_guess_and_decide_the_order(run_server, ncore):
    ncore.add("1", torrent_file("A.Film.1080p.HUN", ["a.1080p.hun.mkv"]), imdb_id=MOVIE, seeders=50)
    ncore.add("2", torrent_file("B.Film.720p", ["b.720p.mkv"]), imdb_id=MOVIE, seeders=5)
    ncore.details = {"1": DESCRIPTION, "2": MEDIAINFO_HU}
    with run_server() as server:
        server.prefer(order=("language", "resolution"))
        first, second = server.streams("movie", MOVIE)
        assert titles([first, second]) == [
            "│ 💿 HD",
            "│ 💎 Full HD",
        ]  # only the second one has Hungarian sound
        assert "🇭🇺 Magyar, 🇯🇵 Japán" in first["description"]
        assert "💬 Magyar" in first["description"]
        assert "🇯🇵 Japán" in second["description"]
        assert "💬 Magyar" in second["description"]


def test_name_tells_the_subtitles_until_the_details_do(run_server, ncore):
    ncore.add("1", torrent_file("A.Film.1080p.HunSub", ["a.mkv"]), imdb_id=MOVIE, seeders=9)
    ncore.add("2", torrent_file("B.Film.1080p.HunSub", ["b.mkv"]), imdb_id=MOVIE, seeders=5)
    ncore.add("3", torrent_file("C.Film.1080p.HunSub", ["c.mkv"]), imdb_id=MOVIE, seeders=1)
    ncore.details = {"2": "Hangsáv: Japán 2.0", "3": "Hangsáv: Japán 2.0<br>Felirat: angol"}
    with run_server() as server:
        marks = ["💬 Magyar" in stream["description"] for stream in server.streams("movie", MOVIE)]
        assert marks == [True, True, False]


def test_texts_are_in_the_language_of_the_user(run_server, ncore):
    ncore.add("1", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=MOVIE)
    ncore.details = {"1": MEDIAINFO_HU}
    with run_server() as server:
        server.prefer(text_language="en")
        (stream,) = server.streams("movie", MOVIE)
        assert "🇭🇺 Hungarian, 🇯🇵 Japanese" in stream["description"]
        assert "💬 Hungarian" in stream["description"]
        server.call(server.services.discovery.remove_tracker, "ncore")
        (problem,) = server.streams("movie", "tt7654321")
        assert problem["description"] == "No tracker is set up."


def test_details_are_asked_for_what_most_people_have(run_server, ncore):
    for number in range(12):
        name = f"Film.{number}.2160p.HUN"
        ncore.add(str(number), torrent_file(name, [f"{number}.mkv"]), imdb_id=MOVIE, seeders=number + 1)
    ncore.add("99", torrent_file("Film.99.480p", ["99.mkv"]), imdb_id=MOVIE, seeders=99)
    ncore.details = {"99": MEDIAINFO_HU}
    with run_server() as server:
        first = server.streams("movie", MOVIE)[0]
        assert "🇭🇺 Magyar, 🇯🇵 Japán" in first["description"]


def test_details_are_asked_for_once_even_after_a_restart(run_server, ncore):
    ncore.add("1", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=MOVIE)
    ncore.details = {"1": MEDIAINFO_HU}
    for _ in range(2):
        with run_server() as server:
            assert "Japán" in server.streams("movie", MOVIE)[0]["description"]
    assert ncore.details_requests == 2  # the NFO and the description


def test_list_does_not_wait_for_details_that_fail(run_server, ncore):
    ncore.add("1", torrent_file("Film.1080p.HUN", ["film.mkv"]), imdb_id=MOVIE)
    ncore.details = {}  # not found
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        assert "🇭🇺 Magyar" in stream["description"]


def test_list_does_not_wait_for_slow_details(run_server, ncore, monkeypatch):
    monkeypatch.setattr("hunsource.areas.discovery._service._TRACKS_TIMEOUT_SECONDS", 0.1)
    ncore.add("1", torrent_file("Film.1080p.HUN", ["film.mkv"]), imdb_id=MOVIE)

    async def slow(*_: object) -> str:
        await asyncio.sleep(5)
        raise AssertionError

    monkeypatch.setattr("hunsource.areas.discovery.trackers.ncore.Ncore.details", slow)
    started = time.monotonic()
    with run_server() as server:
        assert len(server.streams("movie", MOVIE)) == 1
    assert time.monotonic() - started < 3  # shutting down does not wait for it either


@pytest.fixture
def two_movies(tmp_path, ncore):
    with (
        Swarm(tmp_path / "seed1", "A.Film.1080p", {"a.1080p.mkv": 3 * PIECE}) as first,
        Swarm(tmp_path / "seed2", "B.Film.720p", {"b.720p.mkv": 3 * PIECE}) as second,
        Swarm(tmp_path / "seed3", "C.Film.480p", {"c.480p.mkv": 3 * PIECE}) as third,
    ):
        for number, swarm in enumerate((first, second, third), 1):
            ncore.add(str(number), swarm.torrent, imdb_id=MOVIE)
        yield


def test_downloaded_comes_first_then_the_last_used_one(run_server, two_movies):
    with run_server() as server:
        streams = server.streams("movie", MOVIE)
        assert titles(streams) == ["│ 💎 Full HD", "│ 💿 HD", "│ 📼 SD"]
        server.client.get(server.path(streams[2]))  # the whole file
        server.client.head(server.path(streams[1]))
        expected = [
            "╭────────────────────\n│ 📼 SD · ⚡ Letöltve\n╰────────────────────",
            "╭────────────────────\n│ 💿 HD\n├────────────────────\n"
            "│ ⭐ 🕒 Legutóbb használt\n╰────────────────────",
            "╭────────────────────\n│ 💎 Full HD\n╰────────────────────",
        ]
        assert [stream["name"] for stream in server.streams("movie", MOVIE)] == expected
    with run_server() as server:
        assert [stream["name"] for stream in server.streams("movie", MOVIE)] == expected


def test_last_used_belongs_to_the_user(run_server, two_movies):
    with run_server() as server:
        streams = server.streams("movie", MOVIE)
        server.client.head(server.path(streams[1]))
        server.api_key = server.call(server.services.accounts.create, "bela").api_key
        assert titles(server.streams("movie", MOVIE)) == ["│ 💎 Full HD", "│ 💿 HD", "│ 📼 SD"]


def test_new_episode_is_found_even_if_the_stored_results_are_old(run_server, ncore, monkeypatch):
    ncore.add("1", torrent_file("Sorozat.S01E01", ["sorozat.s01e01.mkv"]), imdb_id=MOVIE)
    with run_server() as server:
        server.streams("series", f"{MOVIE}:1:1")
        server.services.discovery._hits._ttl = 0  # what is stored from now on is old at once
        server.services.discovery._hits._entries.clear()
        server.streams("series", f"{MOVIE}:1:9")
        ncore.add("2", torrent_file("Sorozat.S01E02", ["sorozat.s01e02.mkv"]), imdb_id=MOVIE)
        (stream,) = server.streams("series", f"{MOVIE}:1:2")
        assert stream["behaviorHints"]["filename"] == "sorozat.s01e02.mkv"


@pytest.mark.anyio
async def test_expired_value_is_returned_while_it_is_loaded_again():
    cache: Cache[str, int] = Cache(max_entries=5, ttl_seconds=0, stale_seconds=60)
    loaded = 0

    async def load() -> int:
        nonlocal loaded
        loaded += 1
        await asyncio.sleep(0)
        return loaded

    assert await cache.get("a", load) == 1
    assert await cache.get("a", load) == 1  # the old one, at once
    await asyncio.sleep(0.01)
    assert loaded == 2
    assert await cache.get("a", load, fresh=True) == 3


@pytest.mark.anyio
async def test_failed_refresh_keeps_the_old_value():
    cache: Cache[str, int] = Cache(max_entries=5, ttl_seconds=0, stale_seconds=60)

    async def load() -> int:
        return 1

    async def fail() -> int:
        raise httpx.ConnectError("x")

    assert await cache.get("a", load) == 1
    for _ in range(2):
        assert await cache.get("a", fail) == 1
        await asyncio.sleep(0.01)
    with pytest.raises(httpx.ConnectError):
        await cache.get("a", fail, fresh=True)


def test_one_bad_torrent_does_not_take_the_others_with_it(run_server, ncore, monkeypatch, caplog):
    ncore.add("1", torrent_file("Jo.Film.1080p", ["jo.mkv"]), imdb_id=MOVIE)
    ncore.add("2", torrent_file("Rossz.Film.1080p", ["rossz.mkv"]), imdb_id=MOVIE)

    def find(torrent, *_args, **_options):
        if torrent.name.startswith("Rossz"):
            raise IndexError("valami váratlan")
        return ()

    monkeypatch.setattr("hunsource.areas.discovery._service.find_subtitles", find)
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        assert "Jo Film" in stream["description"]
        assert stream["behaviorHints"]["filename"] == "jo.mkv"
    assert "ncore/2" in caplog.text


def test_result_is_listed_even_if_its_card_cannot_be_drawn(run_server, ncore, monkeypatch, caplog):
    ncore.add("1", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=MOVIE)

    def fail(*_args, **_options):
        raise TypeError("valami váratlan")

    monkeypatch.setattr("hunsource.areas.cards._cards.values_of", fail)
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        assert (stream["name"], stream["description"]) == ("HunSource", "film.mkv")
        assert stream["url"]
    assert "TypeError" in caplog.text
