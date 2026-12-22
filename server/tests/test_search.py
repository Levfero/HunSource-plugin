"""A search from the player's identifier to the stream list: names, numbers and trackers together."""

import pytest

from hunsource.areas.discovery._titles import is_about, queries
from hunsource.areas.metadata import Episode, Media
from tests.swarm import torrent_file

SHOW = "tt1234567"


def names(streams: list[dict]) -> list[str]:
    return [stream["behaviorHints"]["filename"] for stream in streams if "url" in stream]


def test_anime_is_found_by_its_number_from_the_beginning(run_server, ncore, catalogs):
    catalogs.cinemeta(SHOW, "One Piece", seasons={1: 61, 2: 16, 3: 14}, genres=["Anime"])
    ncore.add(
        "1", torrent_file("One Piece Batch", ["One Piece - 061.mkv", "One Piece - 062.mkv"]), imdb_id=SHOW
    )
    ncore.add(
        "2", torrent_file("One.Piece.S02", ["One.Piece.S02E01.mkv", "One.Piece.S02E02.mkv"]), imdb_id=SHOW
    )
    with run_server() as server:
        found = names(server.streams("series", f"{SHOW}:2:1"))
        assert sorted(found) == ["One Piece - 062.mkv", "One.Piece.S02E01.mkv"]


def test_kitsu_identifier_works_like_any_other(run_server, ncore, catalogs):
    video = {"id": "kitsu:12:3", "imdbSeason": 1, "imdbEpisode": 3}
    catalogs.answers["meta/series/kitsu:12.json"] = {
        "meta": {"name": "One Piece", "imdb_id": SHOW, "videos": [video]}
    }
    ncore.add("1", torrent_file("One.Piece.S01", ["One.Piece.S01E03.mkv"]), imdb_id=SHOW)
    with run_server() as server:
        for media_id in ("kitsu:12:3", "anime:kitsu:12:3"):
            assert names(server.streams("anime", media_id)) == ["One.Piece.S01E03.mkv"]


def test_both_imdb_entries_of_a_series_are_searched(run_server, ncore):
    ncore.add("1", torrent_file("DBZ.E001", ["DBZ.E001.mkv"]), imdb_id="tt0121220")
    ncore.add("2", torrent_file("Dragon.Ball.Z.S01", ["DBZ.S01E01.mkv"]), imdb_id="tt0214341")
    with run_server() as server:
        assert len(names(server.streams("series", "tt0121220:1:1"))) == 2


def test_torrents_without_an_imdb_identifier_are_found_by_name(run_server, ncore, catalogs):
    catalogs.cinemeta(SHOW, "A visszavágó: Kapj el", seasons={1: 10})
    ncore.add("1", torrent_file("A.Visszavago.S01.1080p", ["a.visszavago.s01e02.mkv"]), imdb_id=None)
    ncore.add("2", torrent_file("Visszavagott.Film.S01", ["visszavagott.s01e02.mkv"]), imdb_id=None)
    ncore.add("3", torrent_file("A.Visszavago.S01.720p", ["masik.s01e02.mkv"]), imdb_id="tt7654321")
    with run_server() as server:
        assert names(server.streams("series", f"{SHOW}:1:2")) == ["a.visszavago.s01e02.mkv"]


def test_name_search_is_not_needed_if_there_are_results(run_server, ncore, catalogs):
    catalogs.cinemeta(SHOW, "Film")
    ncore.add("1", torrent_file("Film.2024", ["film.mkv"]), imdb_id=SHOW)
    with run_server() as server:
        assert names(server.streams("movie", SHOW)) == ["film.mkv"]
        assert (ncore.searches, catalogs.requests) == (1, [])


def test_results_return_as_soon_as_the_tracker_does(run_server, ncore):
    ncore.add("1", torrent_file("Film.2024", ["film.mkv"]), imdb_id=SHOW)
    with run_server() as server:
        ncore.is_down = True
        (notice,) = server.streams("movie", SHOW)
        assert "nCore" in notice["description"]
        ncore.is_down = False
        assert names(server.streams("movie", SHOW)) == ["film.mkv"]


def test_log_tells_what_was_asked_and_found(run_server, ncore, catalogs, caplog):
    caplog.set_level("INFO")
    catalogs.cinemeta(SHOW, "Sorozat", seasons={1: 10, 2: 10})
    ncore.add("1", torrent_file("Sorozat.S02", ["Sorozat.S02E03.mkv"]), imdb_id=SHOW)
    with run_server() as server:
        assert names(server.streams("series", f"{SHOW}:2:3")) == ["Sorozat.S02E03.mkv"]
    lines = [line for line in caplog.messages if f"imdb {SHOW} 2x3" in line]
    assert [line.split(":")[0] for line in lines] == ["Kérés", "Trackerek", "Értelmezés", "Találat"]
    assert "nCore 1" in lines[1]
    assert "cím: Sorozat; rész: 2x3, 13" in lines[2]
    assert "1 lejátszható, az első: Sorozat.S02E03.mkv" in lines[3]


def test_log_tells_which_titles_were_searched_and_which_tracker_failed(run_server, ncore, catalogs, caplog):
    caplog.set_level("INFO")
    catalogs.cinemeta(SHOW, "Film")
    with run_server() as server:
        assert names(server.streams("movie", SHOW)) == []
        ncore.is_down = True
        server.streams("movie", "tt7654321")
    assert f"Trackerek: imdb {SHOW}, név szerint: film: nCore 0" in caplog.messages
    assert "Trackerek: imdb tt7654321: nCore 0 (Az nCore váratlan választ adott.)" in caplog.messages


def test_identifier_that_cannot_be_read_is_in_the_log(run_server, caplog):
    with run_server() as server:
        response = server.client.get(f"/api/{server.api_key}/stremio/stream/series/ismeretlen:12:1:1.json")
        assert response.status_code == 400
    assert "Nem értelmezhető azonosító a lejátszótól: 'ismeretlen:12:1:1'" in caplog.messages


def test_unknown_identifier_is_explained_to_the_viewer(run_server):
    with run_server() as server:
        (notice,) = server.streams("movie", "tmdb:404")
        assert "katalógus" in notice["description"]


@pytest.mark.parametrize(
    ("media", "expected"),
    [
        (
            Media((), ("The Office: Extra", "Az iroda"), (Episode(2, 3),)),
            ["office s02", "the office extra", "office", "iroda s02", "az iroda", "iroda"],
        ),
        (Media((), ("Rurouni Kenshin",)), ["rurouni kenshin"]),
        (Media((), ("Ocean's Eleven",)), ["oceans eleven"]),
    ],
)
def test_queries(media, expected):
    assert queries(media) == expected


@pytest.mark.parametrize(
    ("name", "media", "expected"),
    [
        ("Dune.Part.Two.2024.1080p", Media((), ("Dűne", "Dune"), year=2024), True),
        ("Dune.1984.1080p", Media((), ("Dune",), year=2021), False),
        ("Dune.2022.1080p", Media((), ("Dune",), year=2021), True),
        ("Avengers.Infinity.War.2018", Media((), ("Avengers: Endgame",), year=2019), False),
        ("Avengers.Endgame.2019", Media((), ("Avengers: Endgame",), year=2019), True),
        ("Bosszuallok.2019.HUN", Media((), ("Bosszúállók: Végjáték",), year=2019), True),
        ("Dunes.of.Mars.2021", Media((), ("Dune",), year=2021), False),
        ("A.Dune.utan", Media((), ("Dune",)), True),
        ("The.Office.US.S02", Media((), ("The Office",), (Episode(2, 1),), year=2005), True),
        ("Valami.mas", Media((), ()), False),
    ],
)
def test_torrent_has_to_be_about_the_title(name, media, expected):
    assert is_about(name, media) is expected
