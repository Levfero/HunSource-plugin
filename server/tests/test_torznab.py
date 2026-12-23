"""The way Prowlarr, Sonarr and Radarr ask."""

import asyncio
import time
from xml.etree import ElementTree as ET

import pytest

from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.areas.engine import read_torrent
from tests.swarm import torrent_file

IMDB, OTHER = "tt1234567", "tt7654321"
ATTRIBUTE = "{http://torznab.com/schemas/2015/feed}attr"
RESPONSE = "channel/{http://www.newznab.com/DTD/2010/feeds/attributes/}response"


@pytest.fixture
def server(run_server, ncore):
    with run_server(public_url=None) as server:
        yield server


def ask(server, path: str = "/api/torznab", **parameters: str) -> ET.Element:
    answer = server.client.get(path, params={"apikey": server.api_key} | parameters)
    assert answer.status_code == 200
    assert "xml" in answer.headers["content-type"]
    return ET.fromstring(answer.content)


def titles(feed: ET.Element) -> list[str | None]:
    return [item.findtext("title") for item in feed.iter("item")]


def test_capabilities(server):
    caps = ask(server, "/api/torznab/api", t="caps")
    supported = caps.find("searching/tv-search")
    assert supported is not None
    assert supported.get("supportedParams") == "q,imdbid,tvdbid,tmdbid,season,ep"
    assert [category.get("id") for category in caps.iter("category")] == ["2000", "5000"]


def test_movie_with_everything_a_program_needs(server, ncore):
    data = torrent_file("Film.2024.1080p.HUN & ENG", ["film.mkv"])
    ncore.add("1", data, imdb_id=IMDB, seeders=7)
    feed = ask(server, t="movie", imdbid="1234567")
    (item,) = feed.iter("item")
    assert item.findtext("title") == "Film.2024.1080p.HUN & ENG"
    attributes = {(attribute.get("name"), attribute.get("value")) for attribute in item.iter(ATTRIBUTE)}
    assert {
        ("seeders", "7"),
        ("imdbid", IMDB),
        ("category", "2000"),
        ("infohash", read_torrent(data).info_hash),
        ("language", "Hungarian"),
        ("language", "English"),
    } <= attributes
    enclosure = item.find("enclosure")
    assert enclosure is not None
    url = enclosure.get("url") or ""
    assert url == f"http://testserver/api/{server.api_key}/torrent/ncore/1.torrent"
    assert server.client.get(url).content == data
    assert server.client.get(url.replace(server.api_key, "masik")).status_code == 401


def test_series_by_season_and_episode(server, ncore):
    ncore.add("1", torrent_file("Sorozat.S01", ["s01e01.mkv", "s01e02.mkv"]), imdb_id=IMDB, seeders=9)
    ncore.add("2", torrent_file("Sorozat.S01E02", ["sorozat.s01e02.mkv"]), imdb_id=IMDB, seeders=5)
    ncore.add("3", torrent_file("Sorozat.S02E02", ["sorozat.s02e02.mkv"]), imdb_id=IMDB, seeders=1)
    assert titles(ask(server, t="tvsearch", imdbid=IMDB, season="1", ep="2")) == [
        "Sorozat.S01",
        "Sorozat.S01E02",
    ]
    assert titles(ask(server, t="tvsearch", imdbid=IMDB, season="S02")) == ["Sorozat.S02E02"]
    assert len(titles(ask(server, t="tvsearch", imdbid=IMDB))) == 3
    assert titles(ask(server, t="tvsearch", q="sorozat", season="1", ep="1")) == ["Sorozat.S01"]


def test_series_known_by_another_catalogue(server, ncore, catalogs):
    catalogs.wikidata("P4835", "777", imdb=IMDB)
    catalogs.answers["api.tvmaze.com/lookup/shows?thetvdb=777"] = {
        "name": "Sorozat",
        "externals": {"imdb": IMDB},
    }
    ncore.add("2", torrent_file("Sorozat.S01E02", ["sorozat.s01e02.mkv"]), imdb_id=IMDB)
    assert titles(ask(server, t="tvsearch", tvdbid="777", season="1", ep="2")) == ["Sorozat.S01E02"]


def test_without_an_identifier_it_is_found_by_its_title(server, ncore, catalogs):
    catalogs.cinemeta(IMDB, "Sorozat", seasons={1: 2})
    ncore.add("1", torrent_file("Sorozat.S01E02", ["sorozat.s01e02.mkv"]), imdb_id=None)
    ncore.add("2", torrent_file("Sorozat.Kisokos.S01E02", ["sorozat.kisokos.s01e02.mkv"]), imdb_id=None)
    assert titles(ask(server, t="tvsearch", imdbid=IMDB, season="1", ep="2")) == ["Sorozat.S01E02"]


def test_another_series_with_the_same_title_is_left_out(server, ncore, catalogs):
    """There is a British and an American one, and their torrents often have the same name."""
    catalogs.cinemeta(IMDB, "The Office", seasons={1: 6})
    ncore.add("1", torrent_file("The.Office.S01E01.720p", ["the.office.s01e01.mkv"]), imdb_id=OTHER)
    ncore.add("2", torrent_file("The.Office.S01E01.1080p", ["the.office.s01e01.mkv"]), imdb_id=None)
    for part in ({"season": "1", "ep": "1"}, {"season": "1"}, {}):
        assert titles(ask(server, t="tvsearch", imdbid=IMDB, **part)) == ["The.Office.S01E01.1080p"]
    assert ncore.downloads == ["2"]


def test_another_movie_with_the_same_title_is_left_out(server, ncore, catalogs):
    """Without the year in the name, only the identifier tells a remake from the original."""
    catalogs.cinemeta(IMDB, "Dune", releaseInfo="2021")
    ncore.add("1", torrent_file("Dune.Extended.Edition.1080p", ["dune.mkv"]), imdb_id=OTHER)
    ncore.add("2", torrent_file("Dune.2160p.HDR", ["dune.mkv"]), imdb_id=None)
    assert titles(ask(server, t="movie", imdbid=IMDB)) == ["Dune.2160p.HDR"]
    assert ncore.downloads == ["2"]


@pytest.mark.parametrize(
    ("imdb_id", "expected"),
    [(IMDB, ["The.Office.S01E01.1080p"]), (None, ["The.Office.S01E01.720p", "The.Office.S01E01.1080p"])],
)
def test_same_title_from_another_catalogue(server, ncore, catalogs, imdb_id, expected):
    """If the catalogue does not know the IMDb identifier either, the title has to be enough."""
    catalogs.answers["api.tvmaze.com/lookup/shows?thetvdb=777"] = {
        "name": "The Office",
        "externals": {"imdb": imdb_id},
    }
    ncore.add("1", torrent_file("The.Office.S01E01.720p", ["the.office.s01e01.mkv"]), imdb_id=OTHER)
    ncore.add("2", torrent_file("The.Office.S01E01.1080p", ["the.office.s01e01.mkv"]), imdb_id=None)
    assert titles(ask(server, t="tvsearch", tvdbid="777", season="1", ep="1")) == expected


def test_right_identifier_is_enough_even_if_the_name_is_unusual(server, ncore, catalogs, monkeypatch):
    """The search by identifier may have failed, and then the one by title finds the same torrents."""
    catalogs.cinemeta(IMDB, "Kék film")
    ncore.add("1", torrent_file("Film.Kek.1080p", ["film.mkv"]), imdb_id=IMDB)
    ncore.add("2", torrent_file("Film.Kek.720p", ["film.mkv"]), imdb_id=None)
    fits = ncore._fits
    monkeypatch.setattr(ncore, "_fits", lambda item, kind, text: kind != "imdb" and fits(item, kind, text))
    assert titles(ask(server, t="movie", imdbid=IMDB)) == ["Film.Kek.1080p"]


def test_next_title_is_searched_if_nothing_fits(server, ncore, catalogs):
    catalogs.cinemeta(IMDB, "The Office", seasons={1: 6})
    ncore.add("1", torrent_file("The.Office.Girls.S01", ["the.office.girls.s01e01.mkv"]), imdb_id=None)
    ncore.add("2", torrent_file("The.Office.Season.1", ["the.office.s01e01.mkv"]), imdb_id=None)
    assert titles(ask(server, t="tvsearch", imdbid=IMDB, season="1", ep="1")) == ["The.Office.Season.1"]
    assert ncore.names == ["office s01", "the office"]  # "office" is not needed any more
    assert ncore.downloads == ["1", "2"]  # the first one was found twice


def test_titles_are_searched_once_for_a_whole_season(server, ncore, catalogs):
    catalogs.cinemeta(IMDB, "The Office", seasons={1: 6})
    ncore.add("1", torrent_file("The.Office.Girls.S01", ["the.office.girls.s01e01.mkv"]), imdb_id=None)
    for episode in ("1", "2", "3"):
        assert titles(ask(server, t="tvsearch", imdbid=IMDB, season="1", ep=episode)) == []
    assert ncore.names == ["office s01", "the office", "office"]
    assert ncore.downloads == ["1"]


@pytest.mark.parametrize(
    ("missing", "expected"),
    [([], ["Film.720p", "Film.1080p"]), (["1"], ["Film.1080p"]), (["1", "2"], [])],
    ids=["everything in time", "a part of it", "nothing"],
)
def test_what_is_found_in_time_is_kept(server, ncore, catalogs, late, caplog, missing, expected):
    caplog.set_level("INFO")
    late += missing
    catalogs.cinemeta(IMDB, "Film")
    ncore.add("1", torrent_file("Film.720p", ["film.mkv"]), imdb_id=None)
    ncore.add("2", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=None)
    started = time.monotonic()
    assert titles(ask(server, t="movie", imdbid=IMDB)) == expected
    assert time.monotonic() - started < 5
    assert ("A név szerinti keresés nem ért véget időben." in caplog.messages) == bool(missing)


def test_search_by_title_ends_even_if_the_tracker_is_silent(server, ncore, catalogs, monkeypatch):
    monkeypatch.setattr("hunsource.areas.discovery._service._NAME_SEARCH_TIMEOUT_SECONDS", 0.5)
    catalogs.cinemeta(IMDB, "The Office: Extra", seasons={1: 6})
    search = Tracker.search

    async def silent(tracker: Tracker, query):
        if query.by_name:
            await asyncio.sleep(60)
        return await search(tracker, query)

    monkeypatch.setattr(Tracker, "search", silent)
    started = time.monotonic()
    assert titles(ask(server, t="tvsearch", imdbid=IMDB, season="1", ep="1")) == []
    assert time.monotonic() - started < 5  # each of the four titles could take 8 seconds


def test_pages(server, ncore):
    for number in range(5):
        data = torrent_file(f"Film.{number}.1080p", ["film.mkv"])
        ncore.add(str(number), data, imdb_id=IMDB, seeders=10 - number)
    feed = ask(server, t="search", q="film", offset="1", limit="2")
    assert titles(feed) == ["Film.1.1080p", "Film.2.1080p"]
    response = feed.find(RESPONSE)
    assert response is not None
    assert (response.get("offset"), response.get("total")) == ("1", "5")


@pytest.mark.parametrize(
    ("parameters", "code"),
    [
        ({"apikey": "rossz", "t": "caps"}, "100"),
        ({}, "200"),
        ({"t": "tvsearch", "imdbid": IMDB, "ep": "1"}, "200"),
        ({"t": "movie", "imdbid": "abc"}, "201"),
        ({"t": "tvsearch", "imdbid": IMDB, "season": "x"}, "201"),
        ({"t": "music"}, "202"),
    ],
)
def test_mistakes_have_their_own_numbers(server, parameters, code):
    assert ask(server, **parameters).get("code") == code


def test_questions_without_an_answer_are_empty_lists(server):
    assert titles(ask(server, t="search")) == []  # this is how programs test the connection
    assert titles(ask(server, t="tvsearch", imdbid=IMDB, season="2024", ep="05/13")) == []
