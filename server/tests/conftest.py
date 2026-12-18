from collections.abc import Awaitable, Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import HttpUrl

from stremhu.areas.discovery import Credentials
from stremhu.core.config import Config
from stremhu.startup import Services, create_app
from tests.fake_ncore import FakeNcore
from tests.swarm import listen_address

BASE_URL = "https://stremhu.invalid"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def ncore() -> FakeNcore:
    return FakeNcore()


class Server:
    """A futó program, ahogy egy lejátszó látja."""

    def __init__(self, client: TestClient, api_key: str, services: Services) -> None:
        self.client = client
        self.api_key = api_key
        self.services = services

    def call[T](self, work: Callable[..., Awaitable[T]], *args: object) -> T:
        """Meghív egy aszinkron függvényt a szerver event loopján."""
        assert self.client.portal is not None
        return self.client.portal.call(work, *args)

    def streams(self, media_type: str, media_id: str) -> list[dict]:
        response = self.client.get(f"/api/{self.api_key}/stremio/stream/{media_type}/{media_id}.json")
        assert response.status_code == 200, response.text
        return response.json()["streams"]

    def path(self, stream: dict) -> str:
        assert stream["url"].startswith(f"{BASE_URL}/api/{self.api_key}/stream/")
        return stream["url"].removeprefix(BASE_URL)


@pytest.fixture
def run_server(tmp_path: Path, ncore: FakeNcore) -> Callable[[], AbstractContextManager[Server]]:
    """Elindítja a programot; ugyanabban a tesztben többször is hívható, azonos adatmappával."""
    config = Config(data_dir=tmp_path / "data", public_url=HttpUrl(BASE_URL), torrent_listen=listen_address())
    keys: list[str] = []

    @contextmanager
    def run() -> Iterator[Server]:
        services = Services(config, ncore.transport)
        with TestClient(create_app(config, services)) as client:
            assert client.portal is not None
            if not keys:
                keys.append(client.portal.call(services.accounts.create, "anna").api_key)
                credentials = Credentials("anna", ncore.password)
                client.portal.call(services.discovery.add_tracker, "ncore", credentials)
            yield Server(client, keys[0], services)

    return run
