from datetime import UTC, datetime, timedelta

import pytest

from hunsource.areas.retention._rules import Candidate, Policy, choose
from tests.swarm import PIECE, Swarm

NOW = datetime(2026, 1, 31)
MOVIE = "tt1234567"


def watched(name: str, days_ago: float, gib: int = 10) -> Candidate:
    return Candidate(name, name, gib * 1024**3, "ncore", name, NOW - timedelta(days=days_ago))


@pytest.mark.parametrize(
    ("torrents", "limit", "expected"),
    [
        ([watched("friss", 1), watched("régi", 15)], None, ["régi"]),
        ([watched("a", 13), watched("b", 4)], None, []),
        # When space is short, the least recently watched go first, and only as many as needed.
        ([watched("a", 5), watched("b", 8), watched("c", 6)], 15, ["b", "c"]),
        ([watched("a", 5), watched("b", 8), watched("c", 6)], 25, ["b"]),
        ([watched("a", 5), watched("b", 8)], 20, []),
        # Anything newer than three days stays, even if it does not fit.
        ([watched("a", 2.9), watched("b", 1)], 1, []),
    ],
)
def test_rules(torrents, limit, expected):
    stored = sum(torrent.size for torrent in torrents)
    chosen = choose(torrents, stored, NOW, Policy(keep_days=14, max_storage_gb=limit))
    assert [torrent.name for torrent in chosen] == expected


@pytest.fixture
def movie(tmp_path, ncore, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0)
    with Swarm(tmp_path / "seed", "Film.2024.1080p", {"film.mkv": 5 * PIECE}) as swarm:
        ncore.add("100", swarm.torrent, imdb_id=MOVIE)
        yield swarm


def later(days: int) -> datetime:
    return datetime.now(UTC).replace(tzinfo=None) + timedelta(days=days)


def test_watched_movie_is_deleted_only_when_nothing_holds_it(run_server, ncore, movie, tmp_path):
    files = lambda: [path for path in (tmp_path / "data/downloads").rglob("*") if path.is_file()]  # noqa: E731
    with run_server() as server:
        path = server.path(server.streams("movie", MOVIE)[0])
        assert server.client.get(path).content == movie.contents["film.mkv"]
        clean_up = server.services.retention.clean_up

        assert server.call(clean_up, later(13)) == []
        assert ncore.owed_requests == 0  # the tracker is not asked while there is nothing to delete

        ncore.owed = ["99", "100"]
        assert server.call(clean_up, later(15)) == []
        ncore.owed = None
        assert server.call(clean_up, later(15)) == []
        assert ncore.owed_requests == 2
        assert files()

        ncore.owed = ["99"]
        assert server.call(clean_up, later(15)) == ["Film.2024.1080p"]
        assert files() == []

        # The link kept by the player still works: the movie is downloaded again.
        assert server.client.get(path).content == movie.contents["film.mkv"]


def test_watching_again_extends_the_stay_but_keeps_the_original_tracker(run_server, movie):
    with run_server() as server:
        path = server.path(server.streams("movie", MOVIE)[0])
        server.client.get(path, headers={"Range": "bytes=0-9"})
    with run_server() as server:
        retention = server.services.retention
        (torrent,) = server.services.engine.torrents()
        before = server.call(retention._sources)[torrent.info_hash]
        # The same torrent from another tracker: the engine still seeds on the first one.
        server.call(retention.watched, torrent.info_hash, "masik", "5")
        after = server.call(retention._sources)[torrent.info_hash]
        assert (after.tracker_id, after.torrent_id) == ("ncore", "100")
        assert after.watched_at > before.watched_at
