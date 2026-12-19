import asyncio
import logging
import time
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from hunsource.areas.engine import Direct, Engine, Network, Proxy
from hunsource.areas.vpn._config import parse, render
from hunsource.areas.vpn._probe import Probe, probe
from hunsource.areas.vpn._tunnel import new_proxy, tunnel
from hunsource.core.clock import utc_now
from hunsource.core.errors import AppError, InvalidRequest, NotFound, Unavailable
from hunsource.core.log import describe
from hunsource.core.settings import SettingsStore
from hunsource.core.texts import Text

logger = logging.getLogger(__name__)

_MAX_SERVERS = 20
_CHECK_SECONDS = 2
# A short silence is normal; after a longer one the connection counts as lost, then the next server comes.
_LOST_AFTER_SECONDS = 15
_SWITCH_AFTER_SECONDS = 60
_FAILURES_BEFORE_SWITCH = 3
_MAX_PAUSE_SECONDS = 60


class VpnServer(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    config: str = Field(repr=False)  # the file from the provider, with the private key


class VpnSettings(BaseModel):
    model_config = ConfigDict(frozen=True)

    is_on: bool = False
    servers: tuple[VpnServer, ...] = ()  # the next one follows if one does not answer
    active_id: str | None = None


@dataclass(frozen=True, slots=True)
class ServerState:
    id: str
    name: str
    endpoint: str
    is_active: bool


@dataclass(frozen=True, slots=True)
class VpnState:
    is_on: bool
    connected_since: datetime | None
    problem: Text | None
    servers: tuple[ServerState, ...]


class Vpn:
    """Leads the torrent traffic, and nothing else, through WireGuard.

    While it is on, the engine only knows the entrance of the tunnel. If the tunnel does not work, the
    torrents stop: no failure of this class can make them use the direct connection.
    """

    def __init__(self, settings: SettingsStore, engine: Engine, command: Sequence[str]) -> None:
        self._settings = settings
        self._engine = engine
        self._command = command
        self._saved = VpnSettings()
        self._entrance = new_proxy()
        self._connected_since: datetime | None = None
        self._problem: Text | None = None
        self._changing = asyncio.Lock()
        self._keeper: asyncio.Task[None] | None = None

    async def network(self) -> Network:
        """What the engine has to start with. Call it first, then `start` once the engine is running."""
        try:
            self._saved = await self._settings.load(VpnSettings, or_default=False)
        except ValueError:
            # It may have been on, and the torrents must not start without it.
            logger.error("Olvashatatlan VPN-beállítás, a torrentforgalom áll.")
            self._saved = VpnSettings(is_on=True)
        return self._entrance if self._saved.is_on else Direct()

    async def start(self) -> None:
        async with self._changing:
            if self._saved.is_on:
                self._start_keeper()

    async def close(self) -> None:
        """Close the engine first: it signs off from the trackers through the tunnel."""
        async with self._changing:
            await self._stop_keeper()

    @property
    def state(self) -> VpnState:
        active = self._active()
        servers = tuple(
            ServerState(server.id, server.name, parse(server.config).endpoint, server is active)
            for server in self._saved.servers
        )
        return VpnState(self._saved.is_on, self._connected_since, self._problem, servers)

    @property
    def blocks_traffic(self) -> bool:
        """Whether nothing can be downloaded now because the tunnel does not work."""
        return self._saved.is_on and self._connected_since is None

    async def test(self) -> Probe:
        """Whether others really see the address of the VPN. Asks a server on the internet."""
        if not self._saved.is_on:
            raise InvalidRequest("Előbb kapcsold be a VPN-t.")
        if self._connected_since is None:
            raise Unavailable("A VPN most nem kapcsolódik.")
        return await probe(self._entrance)

    async def turn_on(self) -> None:
        async with self._changing:
            if not self._saved.servers:
                raise InvalidRequest("Előbb adj meg egy VPN-szervert.")
            if not self._saved.is_on:
                await self._apply(is_on=True)

    async def turn_off(self) -> None:
        """From now on the torrents use the direct connection."""
        async with self._changing:
            if self._saved.is_on:
                await self._apply(is_on=False)

    async def add_server(self, name: str, config: str) -> None:
        parse(config)  # raises an error if it is wrong
        server = VpnServer(id=str(uuid.uuid4()), name=name.strip() or "Névtelen", config=config)
        async with self._changing:
            if len(self._saved.servers) >= _MAX_SERVERS:
                raise InvalidRequest("Legfeljebb {count} szerver adható meg.", count=_MAX_SERVERS)
            servers = (*self._saved.servers, server)
            if self._saved.is_on and not self._saved.servers:
                await self._apply(servers=servers)  # it was only waiting for a server
            else:
                await self._save(servers=servers)

    async def remove_server(self, server_id: str) -> None:
        async with self._changing:
            server = self._server(server_id)
            servers = tuple(other for other in self._saved.servers if other is not server)
            if self._saved.is_on and not servers:
                raise InvalidRequest("Az utolsó szerver csak kikapcsolt VPN mellett törölhető.")
            if self._saved.is_on and server is self._active():
                await self._apply(servers=servers, active_id=None)
            else:
                await self._save(servers=servers)

    async def use_server(self, server_id: str) -> None:
        async with self._changing:
            await self._apply(active_id=self._server(server_id).id)

    def _server(self, server_id: str) -> VpnServer:
        for server in self._saved.servers:
            if server.id == server_id:
                return server
        raise NotFound("Nincs ilyen VPN-szerver.")

    def _active(self) -> VpnServer | None:
        servers = self._saved.servers
        return next((s for s in servers if s.id == self._saved.active_id), servers[0] if servers else None)

    async def _save(self, **changes: object) -> None:
        saved = self._saved.model_copy(update=changes)
        await self._settings.save(saved)
        self._saved = saved

    async def _apply(self, **changes: object) -> None:
        """Saves the change first: after a crash the program has to start in the new way."""
        was_on = self._saved.is_on
        await self._stop_keeper()
        await self._save(**changes)
        if self._saved.is_on:
            await self._close_direct_way()
            self._start_keeper()
        elif was_on:
            await self._engine.use_network(Direct())
            logger.info("VPN kikapcsolva, a torrentforgalom közvetlen.")

    async def _close_direct_way(self) -> None:
        """A new entrance to the tunnel. Until somebody listens there, the torrents cannot go anywhere."""
        self._entrance = new_proxy()
        await self._engine.use_network(self._entrance)

    def _start_keeper(self) -> None:
        self._keeper = asyncio.create_task(self._keep_connected(), name="vpn")

    async def _stop_keeper(self) -> None:
        if self._keeper is not None:
            self._keeper.cancel()
            await asyncio.gather(self._keeper, return_exceptions=True)
            self._keeper = None
        self._connected_since = self._problem = None

    async def _keep_connected(self) -> None:
        failures = 0
        while (server := self._active()) is not None:
            try:
                gave_up = await self._run(server, self._entrance)
                failures = 0 if self._connected_since else failures + 1
                if gave_up or failures >= _FAILURES_BEFORE_SWITCH:
                    await self._switch_from(server)
            except Exception as error:
                failures += 1
                is_expected = isinstance(error, AppError)
                self._problem = error.text if is_expected else Text("A VPN váratlan hibával leállt.")
                logger.error("VPN-hiba: %s", describe(error))
            self._connected_since = None
            await asyncio.sleep(min(2**failures, _MAX_PAUSE_SECONDS))
            await self._close_direct_way()  # another program may have taken the port
        self._problem = Text("Nincs megadva VPN-szerver, a torrentforgalom áll.")

    async def _run(self, server: VpnServer, entrance: Proxy) -> bool:
        """Runs the tunnel until it stops (`False`) or stays silent for too long (`True`)."""
        async with tunnel(self._command, render(parse(server.config), entrance)) as running:
            heard_at = time.monotonic()
            while not running.has_stopped:
                if await running.works():
                    heard_at = time.monotonic()
                    self._connected(server)
                silence = time.monotonic() - heard_at
                if silence > _LOST_AFTER_SECONDS:
                    self._lost(server)
                if silence > _SWITCH_AFTER_SECONDS:
                    return True
                await running.wait(_CHECK_SECONDS)
        self._problem = Text("A VPN programja leállt, újraindítom.")
        return False

    def _connected(self, server: VpnServer) -> None:
        if self._connected_since is None:
            logger.info("A VPN kapcsolódott: %s", server.name)
            self._connected_since = utc_now()
            self._problem = None
            self._engine.announce()

    def _lost(self, server: VpnServer) -> None:
        if self._connected_since is not None or self._problem is None:
            logger.warning("A VPN-szerver nem válaszol, a torrentforgalom áll: %s", server.name)
        self._connected_since = None
        self._problem = Text("A VPN-szerver nem válaszol: {server}.", server=server.name)

    async def _switch_from(self, server: VpnServer) -> None:
        servers = self._saved.servers
        following = servers[(servers.index(server) + 1) % len(servers)]
        if following is not server:
            logger.warning("Átállás másik VPN-szerverre: %s", following.name)
            await self._save(active_id=following.id)
