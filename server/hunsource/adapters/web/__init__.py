"""The API of the web interface. Its description for the TypeScript code is in `web/openapi.json`."""

from fastapi import APIRouter, Depends

from hunsource.adapters.web.access import Access, never_store, refuse_other_sites
from hunsource.adapters.web.server import server_router
from hunsource.adapters.web.session import session_router
from hunsource.adapters.web.torrents import torrents_router
from hunsource.adapters.web.trackers import trackers_router
from hunsource.adapters.web.users import users_router
from hunsource.areas.accounts import Accounts
from hunsource.areas.discovery import Discovery
from hunsource.areas.engine import Engine
from hunsource.areas.metadata import Metadata
from hunsource.areas.preferences import PreferenceStore
from hunsource.areas.retention import Retention
from hunsource.core.log import RecentLog


def web_router(
    accounts: Accounts,
    preferences: PreferenceStore,
    discovery: Discovery,
    engine: Engine,
    retention: Retention,
    metadata: Metadata,
    log: RecentLog,
    base_url: str,
    version: str,
) -> APIRouter:
    access = Access(accounts)
    router = APIRouter(prefix="/web", dependencies=[Depends(refuse_other_sites), Depends(never_store)])
    router.include_router(session_router(accounts, base_url, version))
    router.include_router(users_router(accounts, preferences, access, base_url))
    router.include_router(trackers_router(discovery, access))
    router.include_router(torrents_router(retention, engine, access))
    router.include_router(server_router(retention, metadata, log, access))
    return router
