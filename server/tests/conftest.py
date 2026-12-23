import asyncio
from collections.abc import Awaitable, Callable, Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from typing import Any

import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient

from hunsource.areas.accounts import Rights, User
from hunsource.areas.discovery import Credentials
from hunsource.areas.discovery.trackers.base import Tracker
from hunsource.areas.preferences import Preferences
from hunsource.core.config import Config
from hunsource.startup import Services, create_app
from tests.authority import Authority
from tests.fake_catalogs import FakeCatalogs
from tests.fake_ncore import FakeNcore
from tests.swarm import listen_address

BASE_URL = "https://hunsource.invalid"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def ncore() -> FakeNcore:
    return FakeNcore()


@pytest.fixture
def catalogs() -> FakeCatalogs:
    return FakeCatalogs()


@pytest.fixture
def authority() -> Authority:
    return Authority()


@pytest.fixture
def port() -> int:
    """A free one, for HTTPS."""
    return int(listen_address().partition(":")[2])


@pytest.fixture
def late(monkeypatch) -> list[str]:
    """The .torrent files of these torrents do not arrive while there is time to search by name: a second."""
    torrents: list[str] = []
    download = Tracker.download

    async def slow(tracker: Tracker, url: str) -> bytes:
        if url.endswith(tuple(f"={torrent_id}" for torrent_id in torrents)):
            await asyncio.sleep(60)
        return await download(tracker, url)

    monkeypatch.setattr(Tracker, "download", slow)
    monkeypatch.setattr("hunsource.areas.discovery._service._NAME_SEARCH_TIMEOUT_SECONDS", 1)
    return torrents


class Server:
    """The running program as a player sees it."""

    def __init__(self, client: TestClient, api_key: str, services: Services) -> None:
        self.client = client
        self.api_key = api_key
        self.services = services

    def call[T](self, work: Callable[..., Awaitable[T]], *args: object) -> T:
        """Calls an async function on the server's event loop."""
        assert self.client.portal is not None
        return self.client.portal.call(work, *args)

    def streams(
        self,
        media_type: str,
        media_id: str,
        headers: dict[str, str] | None = None,
        *,
        include_storage: bool = False,
    ) -> list[dict]:
        address = f"/api/{self.api_key}/stremio/stream/{media_type}/{media_id}.json"
        response = self.client.get(address, headers=headers)
        assert response.status_code == 200, response.text
        found: list[dict] = response.json()["streams"]
        if include_storage:
            return found
        return [stream for stream in found if not stream.get("name", "").startswith("💾 ")]

    def prefer(self, **preferences: Any) -> None:
        """Saves the preferences of the current user."""
        user = self.call(self.services.accounts.by_api_key, self.api_key)
        self.call(self.services.preferences.save, user.id, Preferences(**preferences))

    def limit_storage(self, user: User, gigabytes: int) -> None:
        """Takes every other limit and right away."""
        self.call(self.services.accounts.change, user.id, user.name, Rights(max_storage_gb=gigabytes))

    def path(self, stream: dict) -> str:
        assert stream["url"].startswith(f"{BASE_URL}/api/{self.api_key}/stream/")
        return self.local(stream["url"])

    def local(self, url: str) -> str:
        return url.removeprefix(BASE_URL)


@pytest.fixture
def run_server(
    tmp_path: Path, ncore: FakeNcore, catalogs: FakeCatalogs
) -> Callable[..., AbstractContextManager[Server]]:
    """Starts the program; a test may call it several times with the same data folder."""
    keys: list[str] = []

    def internet(request: httpx.Request) -> httpx.Response:
        return ncore.handle(request) if request.url.host == "ncore.pro" else catalogs.handle(request)

    @contextmanager
    def run(wireproxy: Sequence[str] = ("wireproxy",), **settings: Any) -> Iterator[Server]:
        usual = {"data_dir": tmp_path / "data", "public_url": BASE_URL, "torrent_listen": listen_address()}
        config = Config(**(usual | settings))
        services = Services(config, httpx.MockTransport(internet), wireproxy)
        with services.log, TestClient(create_app(config, services)) as client:
            assert client.portal is not None
            if not keys:
                keys.append(client.portal.call(services.accounts.create, "anna").api_key)
                credentials = Credentials("anna", ncore.password)
                client.portal.call(services.discovery.add_tracker, "ncore", credentials)
            yield Server(client, keys[0], services)

    return run
