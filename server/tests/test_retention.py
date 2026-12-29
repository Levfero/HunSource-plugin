import time
from datetime import UTC, datetime, timedelta

import pytest

from hunsource.areas.retention._rules import Candidate, Policy, choose, next_cleanup, read_length
from hunsource.areas.retention._service import LastCleanup
from hunsource.core.clock import to_local, to_utc
from tests.swarm import PIECE, Swarm

NOW = datetime(2026, 1, 31)
MOVIE = "tt1234567"


@pytest.mark.parametrize(
    ("text", "hours"),
    [
        ("1 nap 2 óra", 26),
        ("27ó 2p", 27 + 2 / 60),
        ("2 days, 3 hours", 51),
        ("1d 4h 30m", 28.5),
        ("1 hét", 168),
        ("45 perc", 0.75),
        ("-", None),
        ("", None),
        ("0ó 0p", None),
        ("2 hónap", None),
        ("26:30", None),
        ("1 nap?", None),
    ],
)
def test_remaining_time_is_only_read_if_all_of_it_is_clear(text: str, hours: float | None):
    assert read_length(text) == (None if hours is None else timedelta(hours=hours))


def watched(name: str, days_ago: float, *, was_listed: bool = False) -> Candidate:
    watched_at = NOW - timedelta(days=days_ago)
    return Candidate(name, name, 10 * 1024**3, "ncore", name, watched_at, was_listed)


@pytest.mark.parametrize(
    ("torrents", "days", "limit", "expected"),
    [
        ([watched("friss", 1), watched("régi", 15)], 14, None, ["régi"]),
        ([watched("a", 13), watched("b", 4)], 14, None, []),
        # When space is short, the least recently watched go first, and only as many as needed.
        ([watched("a", 5), watched("b", 8), watched("c", 6)], 14, 15, ["b", "c"]),
        ([watched("a", 5), watched("b", 8), watched("c", 6)], 14, 25, ["b"]),
        ([watched("a", 5), watched("b", 8)], 14, 20, []),
        # What has not been on the tracker's list yet stays for three days, even if it does not fit.
        ([watched("a", 2.9), watched("b", 1)], 14, 1, []),
        ([watched("a", 2.9), watched("b", 3)], 0, None, ["b"]),
        # What has been on the tracker's list can go as soon as it is no longer owed (if keep_days allows).
        ([watched("a", 0.1, was_listed=True), watched("b", 1, was_listed=True)], 0, None, ["b", "a"]),
        ([watched("a", 0.1, was_listed=True), watched("b", 1, was_listed=True)], 14, 1, ["b", "a"]),
        # Nothing is too old, but the space may still be limited.
        ([watched("a", 2000), watched("b", 1000)], None, None, []),
        ([watched("a", 2000), watched("b", 1000)], None, 15, ["a"]),
    ],
)
def test_rules(torrents, days, limit, expected):
    stored = sum(torrent.size for torrent in torrents)
    chosen = choose(torrents, stored, NOW, Policy(keep_days=days, max_storage_gb=limit))
    assert [torrent.name for torrent in chosen] == expected


@pytest.mark.parametrize(
    ("after", "expected"),
    [
        (datetime(2026, 1, 31, 3, 59), datetime(2026, 1, 31, 4)),
        (datetime(2026, 1, 31, 4), datetime(2026, 2, 1, 4)),
        (datetime(2026, 1, 31, 23, 10, 5), datetime(2026, 2, 1, 4)),
    ],
)
def test_cleanup_is_once_a_day_at_the_chosen_hour(after, expected):
    assert next_cleanup(after, Policy()) == expected


@pytest.fixture
def movie(tmp_path, ncore, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0)
    monkeypatch.setattr("hunsource.areas.retention._service._PAUSE_SECONDS", 0)
    with Swarm(tmp_path / "seed", "Film.2024.1080p", {"film.mkv": 5 * PIECE}) as swarm:
        ncore.add("100", swarm.torrent, imdb_id=MOVIE)
        yield swarm


def later(days: float) -> datetime:
    return datetime.now(UTC).replace(tzinfo=None) + timedelta(days=days)


def test_watched_movie_is_deleted_only_when_nothing_holds_it(run_server, ncore, movie, tmp_path):
    files = lambda: [path for path in (tmp_path / "data/downloads").rglob("*") if path.is_file()]  # noqa: E731
    with run_server() as server:
        path = server.path(server.streams("movie", MOVIE)[0])
        assert server.client.get(path).content == movie.contents["film.mkv"]
        clean_up = server.services.retention.clean_up
        server.call(server.services.retention.set_policy, Policy(keep_days=14))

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


def test_torrent_is_only_kept_while_the_tracker_requires_it(run_server, ncore, movie):
    with run_server() as server:
        retention = server.services.retention
        server.call(retention.set_policy, Policy(keep_days=0))
        server.client.get(server.path(server.streams("movie", MOVIE)[0]))

        # It is not on the list yet, which may only mean that the tracker is late.
        assert server.call(retention.clean_up, later(2)) == []
        ncore.owed = ["100"]
        assert server.call(retention.clean_up, later(2)) == []
        ncore.owed = []
        assert server.call(retention.clean_up, later(2)) == ["Film.2024.1080p"]


def test_settled_torrent_does_not_have_to_wait_for_the_list(run_server, ncore, movie):
    with run_server() as server:
        retention = server.services.retention
        server.call(retention.set_policy, Policy(keep_days=0))
        server.client.get(server.path(server.streams("movie", MOVIE)[0]))
        ncore.settled = ["100"]
        assert server.call(retention.clean_up, later(0.01)) == ["Film.2024.1080p"]


def test_torrents_are_only_deleted_at_the_daily_cleanup(run_server, ncore, movie):
    tomorrow = next_cleanup(to_local(later(0)), Policy())
    at = lambda days, hours: to_utc(tomorrow + timedelta(days=days, hours=hours))  # noqa: E731
    with run_server() as server:
        retention = server.services.retention
        server.client.get(server.path(server.streams("movie", MOVIE)[0]))
        assert server.call(retention.clean_up_if_time, at(0, 1)) == []  # this one has been done for the day
        server.call(retention._settings.save, Policy(keep_days=0))
        ncore.settled = ["100"]
        assert server.call(retention.clean_up_if_time, at(0, 23)) == []
        # The next daily cleanup deletes it right away once settled.
        assert server.call(retention.clean_up_if_time, at(1, 1)) == ["Film.2024.1080p"]


def test_new_settings_wait_for_the_next_cleanup(run_server):
    now = to_local(later(0))
    with run_server() as server:
        retention = server.services.retention
        server.call(retention._settings.save, LastCleanup(local_time=now - timedelta(hours=12)))
        policy = Policy(cleanup_hour=(now - timedelta(hours=1)).hour)  # today it is too late for this one
        server.call(retention.set_policy, policy)
        assert next_cleanup(server.call(retention._last_cleanup), policy) > now


def test_after_watching_again_the_tracker_has_to_list_it_again(run_server, ncore, movie):
    with run_server() as server:
        retention = server.services.retention
        server.call(retention.set_policy, Policy(keep_days=0))
        server.client.get(server.path(server.streams("movie", MOVIE)[0]))
        ncore.owed = ["100"]
        assert server.call(retention.clean_up, later(2)) == []
        (torrent,) = server.services.engine.torrents()
        retention._noted.clear()
        server.call(retention.watched, torrent.info_hash, "ncore", "100")
        ncore.owed = []
        assert server.call(retention.clean_up, later(2)) == []
        assert server.call(retention.clean_up, later(3.1)) == ["Film.2024.1080p"]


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


def test_hit_and_run_list_of_a_tracker_can_be_ignored(run_server, ncore, movie):
    with run_server() as server:
        retention, discovery = server.services.retention, server.services.discovery
        server.call(retention.set_policy, Policy(keep_days=0))
        server.client.get(server.path(server.streams("movie", MOVIE)[0]))
        ncore.owed = ["100"]
        assert server.call(retention.clean_up, later(1.1)) == []
        asked = ncore.owed_requests
        server.call(discovery.set_heeds_owed, "ncore", False)
        (torrent,) = server.call(retention.torrents)
        assert (torrent.heeds_owed, torrent.is_owed) == (False, None)
        assert torrent.due_at is not None
        assert ncore.owed_requests == asked
    with run_server() as server:
        retention, discovery = server.services.retention, server.services.discovery
        assert not discovery.heeds_owed("ncore")  # remembered
        server.call(discovery.set_heeds_owed, "ncore", True)
        assert server.call(retention.clean_up, later(1.1)) == []
        server.call(discovery.set_heeds_owed, "ncore", False)
        asked = ncore.owed_requests
        assert server.call(retention.clean_up, later(1.1)) == ["Film.2024.1080p"]
        assert ncore.owed_requests == asked


def test_a_single_torrent_can_be_downloaded_as_a_whole(run_server, ncore, tmp_path):
    def wait_for_size(size: int) -> None:
        deadline = time.monotonic() + 20
        while (found := engine.torrents()[0]).size != size:
            assert time.monotonic() < deadline, found
            time.sleep(0.05)

    files = {"a.mkv": 40 * PIECE, "b.mkv": 160 * PIECE}
    with run_server() as server, Swarm(tmp_path / "seed", "Film.1080p", files) as swarm:
        engine, retention = server.services.engine, server.services.retention
        ncore.add("100", swarm.torrent, imdb_id=MOVIE)
        url = server.path(server.streams("movie", MOVIE)[0])
        server.client.get(url, headers={"Range": "bytes=0-9"})
        (torrent,) = engine.torrents()
        assert not torrent.is_whole
        assert torrent.size < torrent.full_size
        server.call(retention.use_whole, torrent.info_hash, True)
        wait_for_size(torrent.full_size)
        assert engine.torrents()[0].is_whole

        server.call(retention.use_whole, torrent.info_hash, False)
        server.call(server.services.discovery.use_whole_torrents, "ncore", True)
        assert not retention.needs_whole(torrent.info_hash, "ncore")  # its own setting is stronger
        assert retention.needs_whole("masik", "ncore")
        server.client.get(url, headers={"Range": "bytes=0-9"})
        assert not engine.torrents()[0].is_whole
    with run_server() as server:
        assert not server.services.retention.needs_whole(torrent.info_hash, "ncore")


def test_giving_up_the_rest_does_not_disturb_the_viewer(run_server, ncore, tmp_path):
    files = {"a.mkv": 40 * PIECE, "b.mkv": 400 * PIECE}
    with run_server() as server, Swarm(tmp_path / "seed", "Film.1080p", files) as swarm:
        engine, retention = server.services.engine, server.services.retention
        ncore.add("100", swarm.torrent, imdb_id=MOVIE)
        server.call(server.services.discovery.use_whole_torrents, "ncore", True)
        url = server.path(server.streams("movie", MOVIE)[0])
        with server.client.stream("GET", url) as response:
            chunks = response.iter_bytes()
            received = len(next(chunks))
            (torrent,) = engine.torrents()
            server.call(retention.use_whole, torrent.info_hash, False)
            received += sum(len(chunk) for chunk in chunks)
        assert received == int(response.headers["Content-Length"])
        assert not engine.torrents()[0].is_whole
