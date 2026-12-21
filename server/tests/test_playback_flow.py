"""The whole path: tracker search, playback link, then reading the video from a real torrent."""

import time

import pytest

from tests.swarm import PIECE, Swarm

MOVIE = "tt1234567"


@pytest.fixture
def movie(tmp_path, ncore):
    files = {"Film.2024.1080p.BluRay.HUN.mkv": 40 * PIECE + 123, "minta/film-sample.mkv": 1000}
    with Swarm(tmp_path / "seed", "Film.2024.1080p.BluRay.HUN-X", files) as swarm:
        ncore.add("100", swarm.torrent, imdb_id=MOVIE, seeders=7, category="hd_hun")
        yield swarm


def test_movie_plays_while_it_downloads(run_server, movie):
    content = movie.contents["Film.2024.1080p.BluRay.HUN.mkv"]
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        assert stream["name"] == "╭────────────────────\n│ 💎 Full HD\n╰────────────────────"
        assert "👥 7" in stream["description"]
        assert "🧲 nCore" in stream["description"]
        assert stream["behaviorHints"]["videoSize"] == len(content)

        middle = server.client.get(server.path(stream), headers={"Range": "bytes=700000-899999"})
        assert middle.status_code == 206
        assert middle.headers["content-range"] == f"bytes 700000-899999/{len(content)}"
        assert middle.content == content[700000:900000]

        whole = server.client.get(server.path(stream))
        assert whole.status_code == 200
        assert whole.headers["content-type"] == "video/x-matroska"
        assert whole.content == content


def test_only_the_requested_part_is_downloaded(run_server, movie):
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        head = server.client.head(server.path(stream))
        assert (head.status_code, head.content) == (200, b"")
        assert movie.uploaded == 0

        tail = server.client.get(server.path(stream), headers={"Range": "bytes=-100"})
        assert tail.content == movie.contents["Film.2024.1080p.BluRay.HUN.mkv"][-100:]
        assert movie.uploaded <= 2 * PIECE


def test_whole_torrent_is_downloaded_if_the_tracker_requires_it(run_server, movie, monkeypatch):
    monkeypatch.setattr("hunsource.areas.discovery.trackers.ncore.Ncore.needs_whole_torrent", True)
    with run_server() as server:
        (stream,) = server.streams("movie", MOVIE)
        server.client.get(server.path(stream), headers={"Range": "bytes=0-9"})
        everything = sum(len(content) for content in movie.contents.values())
        deadline = time.monotonic() + 5
        while server.services.engine.torrents()[0].size < everything:
            assert time.monotonic() < deadline
            time.sleep(0.05)


def test_link_and_downloaded_data_survive_a_restart(run_server, movie):
    with run_server() as server:
        path = server.path(server.streams("movie", MOVIE)[0])
        first = server.client.get(path).content
    movie.stop_seeding()
    with run_server() as server:
        assert server.client.get(path).content == first


def test_series_request_picks_the_episode_from_the_season_pack(run_server, ncore, tmp_path):
    files = {f"Sorozat.S02E0{i}.720p.mkv": 2 * PIECE + i for i in (1, 2, 3)}
    with Swarm(tmp_path / "seed", "Sorozat.S02.720p.WEB-DL", files) as swarm:
        ncore.add("200", swarm.torrent, imdb_id=MOVIE)
        with run_server() as server:
            (stream,) = server.streams("series", f"{MOVIE}:2:3")
            assert stream["behaviorHints"]["filename"] == "Sorozat.S02E03.720p.mkv"
            assert server.client.get(server.path(stream)).content == swarm.contents["Sorozat.S02E03.720p.mkv"]
            assert server.streams("series", f"{MOVIE}:1:3") == []


@pytest.mark.parametrize("header", ["bytes=99999999-", "bytes=5-1", "bytes=-0", "bytes=a-b", "bytes=0-1,5-6"])
def test_impossible_range_is_refused_with_the_size(run_server, movie, header):
    with run_server() as server:
        path = server.path(server.streams("movie", MOVIE)[0])
        response = server.client.get(path, headers={"Range": header})
        assert response.status_code == 416
        assert response.headers["content-range"].startswith("bytes */")


def test_wrong_key_or_token_gives_nothing(run_server, movie):
    with run_server() as server:
        path = server.path(server.streams("movie", MOVIE)[0])
        assert server.client.get(path.replace(server.api_key, "masik")).status_code == 401
        assert server.client.get(path[:-3] + "xyz").status_code == 400
        assert server.client.get("/api/masik/stremio/manifest.json").status_code == 401
        unknown = f"/api/{server.api_key}/stremio/stream/movie/valami:1.json"
        assert server.client.get(unknown).status_code == 400


def test_tracker_problem_is_shown_to_the_viewer(run_server, ncore):
    with run_server() as server:
        ncore.expire_session()
        ncore.password = "megváltozott"
        (notice,) = server.streams("movie", MOVIE)
        assert "nCore" in notice["description"]
        assert "url" not in notice
