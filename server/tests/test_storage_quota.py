"""Per-user storage quotas, file download progress on stream cards, and shared downloaded state."""

from datetime import UTC, datetime, timedelta

from hunsource.areas.accounts import Rights
from hunsource.areas.engine import read_torrent
from hunsource.areas.retention._quota import Quota
from hunsource.areas.retention._rules import Candidate, Policy, choose, due_at, next_cleanup
from hunsource.core.clock import to_local, to_utc
from hunsource.core.texts import Text
from tests.swarm import PIECE, Swarm, torrent_file

MOVIE = "tt1234567"
OTHER_MOVIE = "tt7654321"
GIB = 1024**3
NOW = datetime(2026, 1, 31)


def later(days: float) -> datetime:
    return datetime.now(UTC).replace(tzinfo=None) + timedelta(days=days)


def test_quota_limited_user_torrents_do_not_wait_for_keep_days():
    old = Candidate(
        "a", "a", 10 * GIB, "ncore", "1", NOW - timedelta(days=2), was_listed=True, has_user_quota=True
    )
    regular = Candidate("b", "b", 10 * GIB, "ncore", "2", NOW - timedelta(days=2), was_listed=True)
    policy = Policy(keep_days=14)
    assert due_at(old.watched_at, policy, was_listed=True, has_user_quota=True) == old.watched_at
    assert [c.name for c in choose([old, regular], 20 * GIB, NOW, policy)] == ["a"]


def test_partial_progress_and_shared_downloaded_marker(run_server, ncore, tmp_path):
    with Swarm(tmp_path / "seed", "Film.2024.1080p", {"film.mkv": 20 * PIECE}) as swarm:
        ncore.add("1", swarm.torrent, imdb_id=MOVIE, seeders=5)
        with run_server() as server:
            second = server.call(server.services.accounts.create, "bela")
            # Download just the first piece so the file is partially on disk.
            stream = server.streams("movie", MOVIE)[0]
            assert "⚡" not in stream["name"]
            assert "⬇️" not in stream["name"]
            part = server.client.get(server.path(stream), headers={"Range": f"bytes=0-{PIECE - 1}"})
            assert part.status_code == 206

            partial = server.streams("movie", MOVIE)[0]
            assert "⬇️ " in partial["name"]
            assert "%" in partial["name"]

            # Finish downloading as the first user; the second user sees it as downloaded too.
            full = server.client.get(server.path(stream))
            assert full.content == swarm.contents["film.mkv"]
            for api_key in (server.api_key, second.api_key):
                listed = server.client.get(f"/api/{api_key}/stremio/stream/movie/{MOVIE}.json").json()[
                    "streams"
                ]
                assert "⚡ Letöltve" in listed[0]["name"]
                assert listed[-1]["name"] == "💾 HunSource"
                assert "░ 0%\n📦 0.0 GiB / " in listed[-1]["description"]
                assert "🟢 nCore" in listed[-1]["description"]
                assert "BitHUmen" not in listed[-1]["description"]

            # Turning off show_storage hides the storage summary card.
            server.prefer(show_storage=False)
            without_card = server.streams("movie", MOVIE, include_storage=True)
            assert len(without_card) == 1
            assert "⚡ Letöltve" in without_card[0]["name"]


def test_storage_quota_partial_and_whole_and_shared_download(run_server, ncore, tmp_path, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0)
    monkeypatch.setattr("hunsource.areas.retention._service._PAUSE_SECONDS", 0)
    with (
        Swarm(tmp_path / "seed1", "Film.Egy.2024.1080p", {"film.mkv": 20 * PIECE}) as movie1,
        Swarm(tmp_path / "seed2", "Film.Ketto.2024.1080p", {"film.mkv": 8 * PIECE}) as movie2,
    ):
        ncore.add("10", movie1.torrent, imdb_id=MOVIE, seeders=10)
        ncore.add("20", movie2.torrent, imdb_id=OTHER_MOVIE, seeders=10)
        with run_server() as server:
            retention = server.services.retention
            server.call(retention.set_policy, Policy(keep_days=14))
            anna = server.call(server.services.accounts.by_api_key, server.api_key)
            bela = server.call(server.services.accounts.create, "bela")

            server.limit_storage(bela, 1)
            assert retention.used_bytes(bela.id) == 0

            # Bela watches only 1 piece of movie1 (partial download): used_bytes reflects downloaded bytes.
            bela_streams = server.client.get(f"/api/{bela.api_key}/stremio/stream/movie/{MOVIE}.json").json()[
                "streams"
            ]
            assert bela_streams[-1]["name"] == "💾 HunSource"
            assert (
                bela_streams[-1]["description"]
                == "░░░░░░░░░░ 0%\n📦 0.0 GiB / 1.0 GiB · 🟢 1.0 GiB szabad\n🟢 nCore"
            )
            first_piece = server.client.get(
                server.local(bela_streams[0]["url"]), headers={"Range": f"bytes=0-{PIECE - 1}"}
            )
            assert first_piece.status_code == 206
            partial_used = retention.used_bytes(bela.id)
            assert 0 < partial_used < len(movie1.contents["film.mkv"])

            # Switching movie1 to whole download reserves full_size immediately.
            server.call(retention.use_whole, read_torrent(movie1.torrent).info_hash, True)
            assert retention.used_bytes(bela.id) == len(movie1.contents["film.mkv"])

            # Anna downloads movie2 completely; Bela can still watch it even if Bela's quota is full!
            anna_stream = server.streams("movie", OTHER_MOVIE)[0]
            assert server.client.get(server.path(anna_stream)).content == movie2.contents["film.mkv"]
            assert retention.used_bytes(anna.id) == len(movie2.contents["film.mkv"])
            assert retention.used_bytes(bela.id) == len(movie1.contents["film.mkv"])

            # Simulate Bela's quota being completely full (used == 1 GiB).
            with monkeypatch.context() as full_quota:
                full_quota.setattr(retention, "used_bytes", lambda uid: GIB if uid == bela.id else 0)

                # Movie2 is already downloaded -> still shown and playable for Bela!
                bela_other = server.client.get(
                    f"/api/{bela.api_key}/stremio/stream/movie/{OTHER_MOVIE}.json"
                ).json()["streams"]
                assert len(bela_other) == 2
                assert "⚡ Letöltve" in bela_other[0]["name"]
                assert bela_other[-1]["name"] == "💾 HunSource"
                assert (
                    bela_other[-1]["description"]
                    == "▓▓▓▓▓▓▓▓▓▓ 100%\n📦 1.0 GiB / 1.0 GiB · 🔴 0.0 GiB szabad\n🟢 nCore"
                )
                assert server.client.get(server.local(bela_other[0]["url"])).status_code == 200

                # A new undownloaded movie is hidden with a ⚠️ warning, and blocked on Playback.open.
                with Swarm(tmp_path / "seed3", "Uj.Film.2025.1080p", {"uj.mkv": 4 * PIECE}) as movie3:
                    ncore.add("31", movie3.torrent, imdb_id="tt8888888", seeders=5)
                    anna_new = server.streams("movie", "tt8888888")[0]
                    bela_new_url = server.path(anna_new).replace(server.api_key, bela.api_key)

                    bela_list = server.client.get(
                        f"/api/{bela.api_key}/stremio/stream/movie/tt8888888.json"
                    ).json()["streams"]
                    assert len(bela_list) == 1
                    assert bela_list[0]["name"] == "⚠️ HunSource"
                    assert "Betelt a tárhelykereted" in bela_list[0]["description"]

                    kodi_list = server.client.get(f"/api/{bela.api_key}/kodi/imdb/tt8888888/streams").json()
                    assert kodi_list["streams"] == []
                    assert any("Betelt a tárhelykereted" in err for err in kodi_list["errors"])

                    blocked = server.client.get(bela_new_url)
                    assert blocked.status_code == 403
                    assert "tárhelykeretedet" in blocked.json()["detail"]

            # Daily cleanup frees Bela's settled torrent after 1 day without waiting 14 days.
            ncore.settled = ["10"]
            ncore.owed = []
            removed = server.call(retention.clean_up, later(1.5))
            assert "Film.Egy.2024.1080p" in removed
            assert "Film.Ketto.2024.1080p" not in removed  # Anna has no quota -> waits keep_days=14
            assert retention.used_bytes(bela.id) == 0


def test_manual_cleanup_endpoint_runs_on_demand(run_server, ncore, tmp_path, monkeypatch):
    monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0)
    monkeypatch.setattr("hunsource.areas.retention._service._PAUSE_SECONDS", 0)
    with Swarm(tmp_path / "seed", "Regi.Film.2024.1080p", {"film.mkv": 4 * PIECE}) as movie:
        ncore.add("10", movie.torrent, imdb_id=MOVIE, seeders=5)
        with run_server() as server:
            server.client.post(
                "/web/session/setup",
                json={"name": "anna", "password": "a" * 10},
                headers={"X-HunSource": "1"},
            )
            server.client.get(server.path(server.streams("movie", MOVIE)[0]))
            server.call(server.services.retention.set_policy, Policy(keep_days=0))
            ncore.owed = ["10"]

            # Still owed on the tracker -> nothing deleted.
            first = server.client.post("/web/torrents/cleanup", headers={"X-HunSource": "1"})
            assert first.status_code == 200
            assert first.json() == {"removed": []}

            # Once settled on the tracker, manual cleanup deletes it immediately without waiting a day.
            ncore.settled = ["10"]
            ncore.owed = []
            second = server.client.post("/web/torrents/cleanup", headers={"X-HunSource": "1"})
            assert second.status_code == 200
            assert second.json() == {"removed": ["Regi.Film.2024.1080p"]}


def test_per_user_allowed_trackers_and_tracker_health_indicator(run_server, ncore, tmp_path):
    with Swarm(tmp_path / "seed", "Film.2024.1080p", {"film.mkv": 4 * PIECE}) as movie:
        ncore.add("10", movie.torrent, imdb_id=MOVIE, seeders=5)
        with run_server() as server:
            bela = server.call(server.services.accounts.create, "bela")
            # Download as anna so it appears in the downloaded catalog for allowed users.
            anna_stream = server.streams("movie", MOVIE)[0]
            assert server.client.get(server.path(anna_stream)).content == movie.contents["film.mkv"]
            bela_url = server.path(anna_stream).replace(server.api_key, bela.api_key)

            # Restrict bela to only bithumen (not ncore).
            only_bithumen = Rights(allowed_trackers=["bithumen"])
            server.call(server.services.accounts.change, bela.id, bela.name, only_bithumen)

            # Stremio stream list refuses ncore results and shows no ncore tracker pill.
            bela_streams = server.client.get(f"/api/{bela.api_key}/stremio/stream/movie/{MOVIE}.json").json()[
                "streams"
            ]
            assert any("Nincs engedélyezett tracker" in s["description"] for s in bela_streams)
            assert not any("nCore" in s["description"] for s in bela_streams)

            # Kodi, downloaded catalog, meta, playback, and Torznab all block ncore for bela.
            kodi = server.client.get(f"/api/{bela.api_key}/kodi/imdb/{MOVIE}/streams").json()
            assert kodi["streams"] == []
            assert (
                server.client.get(f"/api/{bela.api_key}/stremio/catalog/movie/downloaded.json").json()[
                    "metas"
                ]
                == []
            )
            assert (
                server.client.get(
                    f"/api/{bela.api_key}/stremio/meta/movie/hunsource:ncore:10.json"
                ).status_code
                == 403
            )
            assert server.client.get(bela_url).status_code == 403
            assert server.client.get(f"/api/{bela.api_key}/torrent/ncore/10.torrent").status_code == 403

            # A failing tracker turns red (🔴) on the status card for anna.
            server.services.discovery._accounts._problems["ncore"] = Text("A(z) nCore most nem érhető el.")
            anna_full = server.streams("movie", MOVIE, include_storage=True)
            assert "🔴 nCore" in anna_full[-1]["description"]

            # Empty search results do not emit a lone storage card (so players report no streams).
            assert (
                server.client.get(f"/api/{server.api_key}/stremio/stream/movie/tt9999999.json").json()[
                    "streams"
                ]
                == []
            )


def test_torrent_started_by_its_subtitle_counts_too(run_server, ncore, tmp_path):
    """Some players ask for the subtitle before the video."""
    with Swarm(tmp_path / "seed", "Film.2024.1080p", {"film.mkv": 8 * PIECE, "film.srt": 2000}) as movie:
        ncore.add("1", movie.torrent, imdb_id=MOVIE, seeders=5)
        with run_server() as server:
            anna = server.call(server.services.accounts.by_api_key, server.api_key)
            (stream,) = server.streams("movie", MOVIE)
            assert server.client.get(server.local(stream["subtitles"][0]["url"])).status_code == 200
            assert server.client.get(server.path(stream)).content == movie.contents["film.mkv"]
            assert server.services.retention.used_bytes(anna.id) >= len(movie.contents["film.mkv"])


def test_quota_looks_at_the_disk_once_for_a_whole_list(run_server, ncore, monkeypatch):
    """Listing hundreds of torrents takes milliseconds, and nothing else can run meanwhile."""
    for number in range(8):
        name = f"Film.2024.{number}.1080p"
        ncore.add(str(number), torrent_file(name, [f"{name}.mkv"]), imdb_id=MOVIE)
    with run_server() as server:
        anna = server.call(server.services.accounts.by_api_key, server.api_key)
        server.limit_storage(anna, 1)
        engine, listings = server.services.engine, []
        torrents = engine.torrents
        monkeypatch.setattr(engine, "torrents", lambda: listings.append(1) or torrents())
        assert len(server.streams("movie", MOVIE)) == 8
        assert len(listings) <= 4


def test_subtitle_does_not_start_a_whole_torrent_over_the_quota(run_server, ncore, tmp_path, monkeypatch):
    """Once it is on the disk, the video could be played too."""
    with Swarm(tmp_path / "seed", "Film.2024.1080p", {"film.mkv": 8 * PIECE, "film.srt": 2000}) as movie:
        ncore.add("1", movie.torrent, imdb_id=MOVIE, seeders=5)
        with run_server() as server:
            anna = server.call(server.services.accounts.by_api_key, server.api_key)
            (stream,) = server.streams("movie", MOVIE)
            subtitle, video = server.local(stream["subtitles"][0]["url"]), server.path(stream)
            server.limit_storage(anna, 1)
            monkeypatch.setattr(server.services.retention, "used_bytes", lambda _: GIB)
            with monkeypatch.context() as whole:
                whole.setattr(server.services.discovery, "needs_whole_torrent", lambda _: True)
                assert server.client.get(subtitle).status_code == 403
                assert server.client.get(video).status_code == 403
                assert server.services.engine.torrents() == []
            # Where only what is watched gets downloaded, a subtitle is nothing.
            assert server.client.get(subtitle).status_code == 200
            assert server.client.get(video).status_code == 403


def test_torrent_over_its_time_waits_for_whoever_is_watching(run_server, ncore, tmp_path, monkeypatch):
    """It was started by a user with a quota, so it goes as soon as possible, but not from under others."""
    monkeypatch.setattr("hunsource.areas.engine._engine._KEEP_PEERS_SECONDS", 0)
    # It reads in the background, so it could come after the clock of the torrent has been put back.
    monkeypatch.setattr("hunsource.areas.playback._preload.Preloader.load_end", lambda *_: None)
    tomorrow = next_cleanup(to_local(later(0)), Policy())
    at = lambda minutes: to_utc(tomorrow + timedelta(minutes=minutes))  # noqa: E731
    with (
        Swarm(tmp_path / "seed1", "Film.Egy.2024.1080p", {"film.mkv": 4 * PIECE}) as movie,
        Swarm(tmp_path / "seed2", "Film.Ketto.2024.1080p", {"film.mkv": 4 * PIECE}) as other,
    ):
        ncore.add("10", movie.torrent, imdb_id=MOVIE, seeders=5)
        ncore.add("20", other.torrent, imdb_id=OTHER_MOVIE, seeders=5)
        with run_server() as server:
            anna = server.call(server.services.accounts.by_api_key, server.api_key)
            bela = server.call(server.services.accounts.create, "bela")
            server.limit_storage(anna, 1)
            retention, engine = server.services.retention, server.services.engine
            path = server.path(server.streams("movie", MOVIE)[0])
            server.client.get(path)
            ncore.settled = ["10", "20"]

            server.client.get(path.replace(server.api_key, bela.api_key))
            # Bela has paused it, and the player has closed the connection.
            (loaded,) = engine._loaded.values()
            loaded.last_read -= 20 * 60
            assert server.call(retention.clean_up_if_time, at(1)) == []
            assert server.call(retention.clean_up_if_time, at(6)) == []

            # Whatever becomes due meanwhile waits for the next day.
            server.client.get(server.path(server.streams("movie", OTHER_MOVIE)[0]))
            for torrent in engine._loaded.values():
                torrent.last_read -= 20 * 60
            asked = ncore.owed_requests
            assert server.call(retention.clean_up_if_time, at(40)) == ["Film.Egy.2024.1080p"]
            assert ncore.owed_requests == asked + 1  # the tracker was not asked while he was watching
            for torrent in engine._loaded.values():
                torrent.last_read -= 20 * 60
            assert server.call(retention.clean_up_if_time, at(60)) == []
            assert server.call(retention.clean_up_if_time, at(24 * 60 + 1)) == ["Film.Ketto.2024.1080p"]


def test_card_counts_with_the_limit_of_the_server(run_server, ncore):
    ncore.add("1", torrent_file("Film.2024.1080p", ["film.mkv"]), imdb_id=MOVIE)
    with run_server() as server:
        server.call(server.services.retention.set_policy, Policy(max_storage_gb=2048))
        card = server.streams("movie", MOVIE, include_storage=True)[-1]
        assert card["name"] == "💾 HunSource"
        bar, used, trackers = card["description"].split("\n")
        assert bar == "░░░░░░░░░░ 0%"
        assert used.startswith("📦 0.0 GiB / 2.0 TiB · 🟢 ")
        assert used.endswith(" szabad")
        assert trackers == "🟢 nCore"


def test_card_counts_with_the_disk_if_nothing_is_limited(run_server, ncore, monkeypatch):
    ncore.add("1", torrent_file("Film.2024.1080p", ["film.mkv"]), imdb_id=MOVIE)
    with run_server() as server:
        monkeypatch.setattr(server.services.retention, "total_used_bytes", lambda: 30 * GIB)
        monkeypatch.setattr(server.services.retention, "free_space", lambda: 70 * GIB)
        card = server.streams("movie", MOVIE, include_storage=True)[-1]
        assert card["description"] == (
            "▓▓▓░░░░░░░ 30%\n📦 30.0 GiB / 100.0 GiB · 🟢 70.0 GiB szabad\n🟢 nCore"
        )


def test_every_reason_is_told_in_the_same_order(run_server, ncore, monkeypatch):
    """The VPN, then the disk, then the user's own limit; Kodi gets all but the first."""
    ncore.add("1", torrent_file("Film.2024.1080p", ["film.mkv"]), imdb_id=MOVIE)
    with run_server() as server:
        anna = server.call(server.services.accounts.by_api_key, server.api_key)
        server.limit_storage(anna, 1)
        monkeypatch.setattr(server.services.retention, "used_bytes", lambda _: GIB)
        monkeypatch.setattr(type(server.services.vpn), "blocks_traffic", True)

        async def problem() -> Text:
            return Text("Betelt a lemez.")

        monkeypatch.setattr(server.services.engine, "storage_problem", problem)
        kodi = server.client.get(f"/api/{server.api_key}/kodi/imdb/{MOVIE}/streams").json()
        monkeypatch.setattr(Quota, "fits", lambda *_: False)
        shown = [stream["description"] for stream in server.streams("movie", MOVIE)]
        assert [text.split(" ")[:2] for text in shown] == [["A", "VPN"], ["Betelt", "a"], ["Betelt", "a"]]
        assert shown[1] == "Betelt a lemez."
        assert "tárhelykereted" in shown[2]
        assert kodi == {"streams": [], "errors": shown[1:]}
