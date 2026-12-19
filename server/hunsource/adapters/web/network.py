"""How players reach the server, and how the server reaches the torrents."""

from datetime import UTC, datetime
from ipaddress import IPv4Address
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from hunsource.adapters.https import HttpsServer, Source
from hunsource.adapters.language import ShownLanguage
from hunsource.adapters.web.access import Access
from hunsource.areas.vpn import Probe, ServerState, Vpn


class HttpsView(BaseModel):
    source: Source
    port: int
    problem: str | None
    is_waiting: bool  # for a certificate; the name does not work until it arrives
    # Where this page can be opened over HTTPS, if the server can tell.
    address: str | None


class HttpsChoice(BaseModel):
    source: Literal["off", "local"]


class DynamicNameChoice(BaseModel):
    host: str = Field(max_length=100)  # from DuckDNS or myaddr
    token: str = Field(repr=False, max_length=200)
    ip: IPv4Address | None  # none: the address of the server on the internet


class OwnCertificate(BaseModel):
    certificate: str  # with the whole chain, in PEM format
    key: str = Field(repr=False)


class VpnView(BaseModel):
    is_on: bool
    connected_since: datetime | None
    problem: str | None
    servers: list[ServerState]


class VpnSwitch(BaseModel):
    is_on: bool


class NewVpnServer(BaseModel):
    name: str = Field(max_length=100)
    config: str = Field(repr=False)  # the WireGuard file from the provider


def network_router(https: HttpsServer, vpn: Vpn, access: Access) -> APIRouter:
    router = APIRouter(dependencies=[Depends(access.admin)])

    @router.get("/https")
    async def read_https(request: Request, language: ShownLanguage) -> HttpsView:
        state = https.state
        return HttpsView(
            source=state.source,
            port=state.port,
            problem=state.problem.to(language) if state.problem else None,
            is_waiting=state.is_waiting,
            address=https.address(request.url.hostname),
        )

    @router.put("/https", status_code=204)
    async def set_https(choice: HttpsChoice) -> None:
        await (https.use_local() if choice.source == "local" else https.turn_off())

    @router.put("/https/name", status_code=204)
    async def set_name(choice: DynamicNameChoice) -> None:
        ip = str(choice.ip) if choice.ip else None
        await https.use_name(choice.host.strip().lower(), choice.token.strip(), ip)

    @router.put("/https/certificate", status_code=204)
    async def set_certificate(own: OwnCertificate) -> None:
        await https.use_own(own.certificate, own.key)

    @router.get("/vpn")
    async def read_vpn(language: ShownLanguage) -> VpnView:
        state = vpn.state
        since = state.connected_since
        return VpnView(
            is_on=state.is_on,
            connected_since=since.replace(tzinfo=UTC) if since else None,
            problem=state.problem.to(language) if state.problem else None,
            servers=list(state.servers),
        )

    @router.put("/vpn", status_code=204)
    async def switch_vpn(switch: VpnSwitch) -> None:
        await (vpn.turn_on() if switch.is_on else vpn.turn_off())

    @router.post("/vpn/test")
    async def test_vpn() -> Probe:
        return await vpn.test()

    @router.post("/vpn/servers", status_code=204)
    async def add_vpn_server(new: NewVpnServer) -> None:
        await vpn.add_server(new.name, new.config)

    @router.delete("/vpn/servers/{server_id}", status_code=204)
    async def remove_vpn_server(server_id: str) -> None:
        await vpn.remove_server(server_id)

    @router.post("/vpn/servers/{server_id}/use", status_code=204)
    async def use_vpn_server(server_id: str) -> None:
        await vpn.use_server(server_id)

    return router
