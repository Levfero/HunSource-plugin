"""The API of the web interface. Its description for the TypeScript code is in `web/openapi.json`."""

from collections.abc import Callable

from fastapi import APIRouter, Depends

from hunsource.adapters.address import Addresses
from hunsource.adapters.https import HttpsServer
from hunsource.adapters.web.access import Access, never_store, refuse_other_sites
from hunsource.adapters.web.cards import cards_router
from hunsource.adapters.web.network import network_router
from hunsource.adapters.web.playbacks import playbacks_router
from hunsource.adapters.web.server import server_router
from hunsource.adapters.web.session import pairing_router, session_router
from hunsource.adapters.web.torrents import torrents_router
from hunsource.adapters.web.trackers import tracker_names_router, trackers_router
from hunsource.adapters.web.users import users_router
from hunsource.areas.accounts import Accounts
from hunsource.areas.cloud import Cloud
from hunsource.areas.discovery import Discovery
from hunsource.areas.engine import Engine
from hunsource.areas.metadata import Metadata
from hunsource.areas.playback import Playback
from hunsource.areas.preferences import PreferenceStore
from hunsource.areas.retention import Retention
from hunsource.areas.vpn import Vpn
from hunsource.core.backup import Backups
from hunsource.core.log import RecentLog
from hunsource.core.settings import SettingsStore


def web_router(
    accounts: Accounts,
    preferences: PreferenceStore,
    discovery: Discovery,
    playback: Playback,
    settings: SettingsStore,
    engine: Engine,
    retention: Retention,
    metadata: Metadata,
    cloud: Cloud,
    vpn: Vpn,
    https: HttpsServer,
    backups: Backups,
    log: RecentLog,
    restart: Callable[[], None],
    addresses: Addresses,
    version: str,
) -> APIRouter:
    access = Access(accounts)
    router = APIRouter(prefix="/web", dependencies=[Depends(refuse_other_sites), Depends(never_store)])
    router.include_router(session_router(accounts, retention, addresses, version))
    router.include_router(pairing_router(accounts, access))
    router.include_router(
        users_router(accounts, preferences, metadata, retention, playback, access, addresses)
    )
    router.include_router(cards_router(access))
    router.include_router(trackers_router(discovery, access))
    router.include_router(tracker_names_router(discovery, access))
    router.include_router(torrents_router(retention, engine, accounts, access))
    router.include_router(playbacks_router(playback, accounts, access))
    router.include_router(network_router(https, vpn, access))
    router.include_router(
        server_router(settings, retention, engine, metadata, cloud, backups, log, restart, access)
    )
    return router
