"""Typing a title in the player, and choosing from the trackers' torrents."""

from urllib.parse import quote

import pytest

from hunsource.areas.accounts import Rights
from hunsource.areas.discovery._picking import list_episodes
from tests.swarm import PIECE, Swarm, torrent_file
from tests.test_episode_picking import torrent


def search(server, kind: str, text: str) -> list[dict]:
    address = f"/api/{server.api_key}/stremio/catalog/{kind}/search/search={quote(text, safe='')}.json"
    return server.client.get(address).json()["metas"]


def meta(server, kind: str, identifier: str) -> dict:
    return server.client.get(f"/api/{server.api_key}/stremio/meta/{kind}/{identifier}.json").json()["meta"]


@pytest.fixture
def season(tmp_path, ncore):
    files = {f"S04/Musor.S04E0{n}.mkv": 2 * PIECE + n for n in (2, 1)} | {"S04/Musor.S04E01.hun.srt": 100}
    with Swarm(tmp_path / "seed", "Magyar.Musor.S04.720p", files) as swarm:
        ncore.add("7", swarm.torrent, imdb_id=None, seeders=9)
        yield swarm


def test_movies_and_series_are_listed_separately(run_server, ncore, season):
    ncore.add("8", torrent_file("Magyar.Musor.A.Film.1080p", ["film.mkv"]), imdb_id="tt1234567", seeders=3)
    ncore.add("9", torrent_file("Magyar.Musor.Zene", ["zene.mp3"]), imdb_id=None)
    with run_server() as server:
        (movie,) = search(server, "movie", "magyar  műsor")
        assert (movie["id"], movie["name"]) == ("hunsource:ncore:8", "Magyar.Musor.A.Film.1080p")
        assert "tt1234567" in movie["poster"]
        assert "nCore | 👥 3" in movie["description"]
        (series,) = search(server, "series", "Magyar Műsor")
        assert (series["id"], series["posterShape"]) == ("hunsource:ncore:7", "square")
        assert ncore.searches == 1  # both questions are one search


def test_chosen_episode_is_played(run_server, season):
    with run_server() as server:
        (found,) = search(server, "series", "magyar musor")
        first, second = meta(server, "series", found["id"])["videos"]
        assert (first["season"], first["episode"], first["title"]) == (4, 1, "Musor.S04E01.mkv")
        assert second["episode"] == 2
        (stream,) = server.streams("series", first["id"])
        assert "👥 9" in stream["description"]
        assert [subtitle["label"] for subtitle in stream["subtitles"]] == ["Mellékelt"]
        assert server.client.get(server.path(stream)).content == season.contents["S04/Musor.S04E01.mkv"]
        # The episode picker of the player may have the identifier of the old server.
        old = first["id"].replace("hunsource:", "stremhu-source:")
        assert server.streams("series", old)[0]["behaviorHints"]["filename"] == "Musor.S04E01.mkv"


def test_chosen_movie_is_played_whatever_the_preferences_hide(run_server, ncore):
    ncore.add("8", torrent_file("Film.480p", ["extra/a.mkv", "film.mkv"]), imdb_id=None)
    with run_server() as server:
        server.prefer(resolutions=(1080,), min_seeders=100)
        (found,) = search(server, "movie", "film")
        page = meta(server, "movie", found["id"])
        assert page["behaviorHints"]["defaultVideoId"] == found["id"]
        assert len(server.streams("movie", found["id"])) == 1


def test_torrent_can_be_opened_after_a_restart(run_server, ncore):
    ncore.add("8", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=None)
    with run_server() as server:
        (found,) = search(server, "movie", "film")
    with run_server() as server:
        assert meta(server, "movie", found["id"])["name"] == "Film.1080p"
        assert len(server.streams("movie", found["id"])) == 1


def test_search_can_be_turned_off(run_server, ncore):
    ncore.add("8", torrent_file("Film.1080p", ["film.mkv"]), imdb_id=None)
    with run_server() as server:
        server.prefer(player_search=False)
        assert search(server, "movie", "film") == []
        assert ncore.searches == 0
        assert search(server, "movie", "") == []


@pytest.mark.parametrize(
    ("identifier", "status"),
    [("hunsource:ncore:999", 404), ("hunsource:nincs:1", 404), ("tt1234567", 400), ("hunsource:../x:1", 404)],
)
def test_unknown_torrent(run_server, identifier, status):
    with run_server() as server:
        answer = server.client.get(f"/api/{server.api_key}/stremio/meta/movie/{identifier}.json")
        assert answer.status_code == status


def test_manifest_offers_the_search_and_downloaded_catalogs(run_server):
    with run_server() as server:
        manifest = server.client.get(f"/api/{server.api_key}/stremio/manifest.json").json()
        assert [(catalog["id"], catalog["type"]) for catalog in manifest["catalogs"]] == [
            ("search", "movie"),
            ("search", "series"),
            ("downloaded", "movie"),
            ("downloaded", "series"),
        ]
        assert "hunsource:" in manifest["resources"][0]["idPrefixes"]


def downloaded(server, kind: str) -> list[dict]:
    return server.client.get(f"/api/{server.api_key}/stremio/catalog/{kind}/downloaded.json").json()["metas"]


def test_downloaded_catalog_lists_started_and_completed_torrents(run_server, ncore, season, tmp_path):
    with Swarm(tmp_path / "movie-seed", "Magyar.Film.2024.1080p", {"film.mkv": 4 * PIECE}) as movie:
        ncore.add("8", movie.torrent, imdb_id="tt1234567", seeders=3)
        with run_server() as server:
            assert downloaded(server, "movie") == []
            assert downloaded(server, "series") == []

            # Download the whole movie (known IMDb ID) and only one episode of the series (no IMDb ID).
            stream = server.streams("movie", "tt1234567")[0]
            assert server.client.get(server.path(stream)).content == movie.contents["film.mkv"]
            (found_series,) = search(server, "series", "magyar musor")
            first_ep = meta(server, "series", found_series["id"])["videos"][0]
            ep_stream = server.streams("series", first_ep["id"])[0]
            assert (
                server.client.get(server.path(ep_stream)).content == season.contents["S04/Musor.S04E01.mkv"]
            )

            # Off by default: nothing is shown until the user enables the catalogue.
            assert downloaded(server, "movie") == []
            assert downloaded(server, "series") == []

            server.prefer(downloaded_catalog=True)
            (listed_movie,) = downloaded(server, "movie")
            assert listed_movie["id"] == "tt1234567"
            assert "tt1234567" in listed_movie["poster"]
            assert "⚡ Letöltve" in listed_movie["description"]

            (listed_series,) = downloaded(server, "series")
            assert listed_series["id"] == "hunsource:ncore:7"
            assert "⬇️ " in listed_series["description"]

            server.prefer(downloaded_catalog=False)
            assert downloaded(server, "movie") == []
            assert downloaded(server, "series") == []

            server.prefer(downloaded_catalog=True)
            user = server.call(server.services.accounts.by_api_key, server.api_key)
            server.call(server.services.accounts.change, user.id, user.name, Rights(max_age=12))
            assert downloaded(server, "movie") == []
            assert downloaded(server, "series") == []


def test_downloaded_catalog_reads_every_torrent_only_once(run_server, ncore, tmp_path, monkeypatch):
    with (
        Swarm(tmp_path / "seed1", "Elso.Film.2024", {"film.mkv": PIECE}) as first,
        Swarm(tmp_path / "seed2", "Masodik.Film.2024", {"film.mkv": PIECE}) as second,
    ):
        ncore.add("1", first.torrent, imdb_id="tt1234567", seeders=3)
        ncore.add("2", second.torrent, imdb_id="tt7654321", seeders=3)
        with run_server() as server:
            server.prefer(downloaded_catalog=True)
            discovery, read = server.services.discovery, []
            listing = discovery.listing
            monkeypatch.setattr(discovery, "listing", lambda *key: read.append(key) or listing(*key))
            server.client.get(server.path(server.streams("movie", "tt1234567")[0]))
            for kind in ("movie", "series", "movie"):
                downloaded(server, kind)
            assert read == [("ncore", "1")]
            server.client.get(server.path(server.streams("movie", "tt7654321")[0]))
            assert {card["id"] for card in downloaded(server, "movie")} == {"tt1234567", "tt7654321"}
            assert read == [("ncore", "1"), ("ncore", "2")]


def test_settings_button_of_the_player_opens_the_web_page(run_server):
    with run_server() as server:
        addon = f"/api/{server.api_key}/stremio"
        assert server.client.get(f"{addon}/manifest.json").json()["behaviorHints"]["configurable"]
        answer = server.client.get(f"{addon}/configure", follow_redirects=False)
        assert answer.headers["location"] == "/#/lista"


@pytest.mark.parametrize(
    ("contents", "expected"),
    [
        (torrent("Ocean's 8", "Ocean's 8.mkv"), []),
        (torrent("Sorozat.S02E05.1080p", "sorozat.s02e05.mkv"), [(2, 5)]),
        (torrent("Anime", "Anime - 01.mkv", "Anime - 02.mkv", "NCOP 03.mkv"), [(1, 1), (1, 2)]),
        (torrent("Sorozat", "2. évad/01.avi", "1. évad/01.avi", "1. évad/02.avi"), [(1, 1), (1, 2), (2, 1)]),
        (torrent("Film", "Film.mkv", "Sample/sample.mkv"), []),
        (torrent("Avatar.2009.R5.DVDRip.XviD", "Avatar.2009.R5.DVDRip.XviD.avi"), []),
        (torrent("Death.Race.2008.1080p.BluRay", "Death.Race.2008.1080p.BluRay.mkv"), []),
        (torrent("Anime", "[2019.07.10] Anime - 01.mkv", "[2019.07.10] Anime - 02.mkv"), [(1, 1), (1, 2)]),
        (
            torrent(
                "Sorozat.2024.03.04.1080p",
                "Sorozat - 01.mkv",
                "Sorozat - 02.mkv",
                "Sorozat - 03.mkv",
                "Sorozat - 04.mkv",
            ),
            [(1, 1), (1, 2), (1, 3), (1, 4)],
        ),
        (torrent("Sorozat.S01E05.2024.03.04.1080p", "Sorozat.S01E05.2024.03.04.1080p.mkv"), [(1, 5)]),
        (
            torrent(
                "Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG",
                "Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG.mkv",
            ),
            [(2026, 1206)],
        ),
        (
            torrent(
                "Formula.1.2026.R21.2160p.Las.Vegas.Race.F1TV.UHD.DD.5.1.HLG.HEVC.HUN-B4",
                "Formula.1.2026.R21.2160p.Las.Vegas.Race.F1TV.UHD.DD.5.1.HLG.HEVC.HUN-B4.mkv",
            ),
            [(2026, 21)],
        ),
        (
            torrent(
                "Formula1.2026.R21.Las.Vegas.Verseny.HDTV.HUN.1080i.H.264-JVC",
                "jvc-f1.2026.r21.ver.hdtv.1080i.mkv",
                "Sample.mkv",
            ),
            [(2026, 21)],
        ),
        (
            torrent(
                "Formula.1.2026x21.Las.Vegas.Race.SkyF1HD.1080p",
                "01.Pre-Race.Buildup.mp4",
                "02.Race.Session.mp4",
            ),
            [(2026, 21)],
        ),
    ],
)
def test_episodes_of_a_torrent(contents, expected):
    assert [(episode.season, episode.number) for episode in list_episodes(contents)] == expected


def test_single_file_formula1_torrents_appear_under_series(run_server, ncore):
    ncore.add(
        "10",
        torrent_file(
            "Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG",
            ["Formula1.2026.12.06.Abu.Dhabi.Futam.HDTV.720p.x264.Hun-BLG.mkv"],
        ),
        imdb_id="tt1540109",
        seeders=25,
    )
    ncore.add(
        "11",
        torrent_file(
            "Formula1.2026.R23.Abu.Dhabi.Verseny.HDTV.HUN.1080i.H.264-JVC",
            ["jvc-f1.2026.r23.ver.hdtv.1080i.mkv"],
        ),
        imdb_id="tt6758316",
        seeders=18,
    )
    with run_server() as server:
        assert search(server, "movie", "formula1") == []
        found = search(server, "series", "formula1")
        assert [item["id"] for item in found] == ["hunsource:ncore:10", "hunsource:ncore:11"]
        dated_video = meta(server, "series", "hunsource:ncore:10")["videos"][0]
        assert dated_video["season"] == 2026
        assert dated_video["released"] == "2026-12-06T00:00:00.000Z"
        assert len(server.streams("series", dated_video["id"])) == 1
