import asyncio
import logging
import operator
from collections.abc import Callable

import pytest
from itsdangerous import URLSafeSerializer
from sqlalchemy import text

from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery._totp import one_time_code
from hunsource.areas.engine._pieces import PieceReader
from hunsource.areas.playback import ByteRange
from hunsource.areas.playback._links import LinkSigner, Target
from hunsource.areas.playback._ranges import parse_range
from hunsource.core.cache import Cache, Latest
from hunsource.core.config import Config
from hunsource.core.db import Database
from hunsource.core.errors import InvalidRequest, NotAllowed
from hunsource.core.sizes import GIB, gibibytes, shown
from hunsource.core.tasks import Background, cancel, repeat


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (None, (0, 99)),
        ("bytes=10-19", (10, 19)),
        ("bytes=90-500", (90, 99)),
        ("bytes=-5", (95, 99)),
        ("bytes=7-", (7, 99)),
    ],
)
def test_range(header, expected):
    assert parse_range(header, 100) == ByteRange(*expected)


def test_link_from_hunsource_source_still_works_with_the_same_key():
    old = {"indexer_id": "ncore", "torrent_id": "5", "file_index": 2, "playback_id": "x", "imdb_id": None}
    token = URLSafeSerializer("kulcs", salt="stream-token").dumps(old)
    assert LinkSigner("kulcs").read(token) == Target("ncore", "5", 2)
    with pytest.raises(InvalidRequest):
        LinkSigner("masik").read(token)


def test_signing_key_is_created_once(tmp_path):
    config = Config(data_dir=tmp_path / "data")
    assert config.signing_key() == config.signing_key()
    assert len(config.signing_key()) >= 32


def test_empty_signing_key_is_replaced(tmp_path):
    """A full disk can leave an empty file behind, and anybody could sign with an empty key."""
    (tmp_path / "signing.key").touch()
    config = Config(data_dir=tmp_path)
    key = config.signing_key()
    assert len(key) >= 32
    assert config.signing_key() == key


@pytest.mark.anyio
async def test_cache_shares_the_load_and_never_keeps_errors():
    cache: Cache[str, int] = Cache(max_entries=2, ttl_seconds=60)
    calls = 0

    async def load() -> int:
        nonlocal calls
        calls += 1
        await asyncio.sleep(0)
        if calls == 1:
            raise InvalidRequest("hiba")
        return calls

    failed = await asyncio.gather(*(cache.get("a", load) for _ in range(3)), return_exceptions=True)
    assert [type(error) for error in failed] == [InvalidRequest] * 3
    assert [await cache.get("a", load) for _ in range(3)] == [2, 2, 2]
    await cache.get("b", load)
    await cache.get("c", load)  # pushes out "a", the least recently used key
    assert await cache.get("a", load) == 5


@pytest.mark.anyio
async def test_cancelled_waiter_does_not_stop_the_shared_load():
    cache: Cache[str, int] = Cache(max_entries=2, ttl_seconds=60)
    release = asyncio.Event()

    async def load() -> int:
        await release.wait()
        return 1

    impatient, patient = (asyncio.create_task(cache.get("a", load)) for _ in range(2))
    await asyncio.sleep(0)
    impatient.cancel()
    release.set()
    assert await patient == 1


@pytest.mark.anyio
async def test_database_does_not_wait_for_the_disk_after_every_change(tmp_path):
    db = Database(tmp_path / "x.db")
    db.prepare()
    normal = 1  # the default, 2, would wait
    assert await db.run(lambda session: session.scalar(text("PRAGMA synchronous"))) == normal
    db.close()


@pytest.mark.anyio
async def test_accounts(tmp_path):
    db = Database(tmp_path / "x.db")
    db.prepare()
    accounts = Accounts(db)
    anna = await accounts.create(" anna ")
    assert await accounts.by_api_key(anna.api_key) == anna
    assert anna.api_key not in repr(anna)
    for name in ("anna", "  "):
        with pytest.raises(InvalidRequest):
            await accounts.create(name)
    with pytest.raises(NotAllowed):
        await accounts.by_api_key("nincs ilyen")
    db.close()


class FakeHandle:
    """A torrent that has the given `pieces`."""

    def __init__(self, *pieces: int) -> None:
        self.pieces = pieces
        self.requested: list[int] = []

    def have_piece(self, piece: int) -> bool:
        return piece in self.pieces

    def read_piece(self, piece: int) -> None:
        self.requested.append(piece)


@pytest.mark.anyio
async def test_waiting_viewer_is_served_after_the_torrent_is_added_again():
    reader = PieceReader()
    before, after = FakeHandle(7), FakeHandle(7)
    reader.attach("a", before)  # pyright: ignore[reportArgumentType]
    waiting = asyncio.create_task(reader.read("a", 7))
    await asyncio.sleep(0.01)
    assert before.requested == [7]  # no answer will come to this: the torrent was removed meanwhile
    reader.detach("a")
    reader.attach("a", after)  # pyright: ignore[reportArgumentType]
    assert after.requested == [7]
    reader.on_read("a", 7, b"adat", 0)
    assert await waiting == b"adat"


def test_one_time_code_is_what_an_authenticator_shows():
    """The examples of RFC 6238, with their last six digits."""
    secret = "gezd gnbv gy3t qojq gezd gnbv gy3t qojq"
    codes = {59: "287082", 1111111109: "081804", 2000000000: "279037"}
    assert {now: one_time_code(secret, now) for now in codes} == codes
    with pytest.raises(InvalidRequest):
        one_time_code("nem titok!")


def test_only_the_latest_are_remembered():
    latest = Latest[str, int](2)
    latest["a"] = 1
    latest["b"] = 2
    latest["a"] = 3  # counts as new again
    latest["c"] = 4
    assert dict(latest) == {"a": 3, "c": 4}


@pytest.mark.parametrize(
    "write",
    [
        lambda latest, new: latest.update(new),
        lambda latest, new: latest.update(**new),
        lambda latest, new: latest.update(new.items()),
        operator.ior,
        lambda latest, new: [latest.setdefault(key, value) for key, value in new.items()],
    ],
    ids=["update", "keywords", "pairs", "|=", "setdefault"],
)
def test_no_way_of_writing_gets_past_the_limit(write: Callable[[Latest[str, int], dict[str, int]], object]):
    latest = Latest[str, int](2)
    latest["a"] = 1
    write(latest, {"b": 2, "c": 3, "d": 4})
    assert dict(latest) == {"c": 3, "d": 4}
    assert latest.setdefault("c", 5) == 3
    write(latest, {"e": 6})
    assert dict(latest) == {"d": 4, "e": 6}  # only looking at "c" has not made it newer


def test_sizes_as_people_read_them():
    assert (gibibytes(GIB * 3 // 2), gibibytes(GIB // 3, 2)) == ("1.5", "0.33")
    assert (shown(0), shown(5 * GIB), shown(2048 * GIB)) == ("0.0 GiB", "5.0 GiB", "2.0 TiB")


@pytest.mark.anyio
async def test_repeated_work_survives_a_failure(caplog):
    done = asyncio.Event()
    times: list[int] = []

    async def work() -> None:
        times.append(1)
        if len(times) == 1:
            raise OSError("titok")
        done.set()

    logger = logging.getLogger("hunsource.teszt")
    task = asyncio.create_task(repeat(work, first=0, every=0, logger=logger, failure="Nem sikerült"))
    await asyncio.wait_for(done.wait(), 5)
    await cancel(task, None)
    assert task.cancelled()
    assert [record.getMessage() for record in caplog.records] == ["Nem sikerült: OSError"]


@pytest.mark.anyio
async def test_background_tasks_end_with_their_owner():
    background = Background()
    ended: list[str] = []

    async def work(name: str, seconds: float) -> str:
        try:
            await asyncio.sleep(seconds)
        finally:
            ended.append(name)
        return name

    quick = background.start(work("gyors", 0))
    await background.finish()
    assert (await quick, len(background)) == ("gyors", 0)
    background.start(work("lassú", 60))
    await asyncio.sleep(0)
    await background.close()
    assert ended == ["gyors", "lassú"]
