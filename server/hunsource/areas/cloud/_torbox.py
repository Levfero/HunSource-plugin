"""The API of TorBox: https://api.torbox.app/docs"""

from collections.abc import Collection
from dataclasses import dataclass
from typing import Any

import httpx2 as httpx

_API = "https://api.torbox.app/v1/api"
_FREE_PLAN = 0
_UPLOAD_SECONDS = 120  # a thousand files took it ten, and the torrent is lost if we hang up before that


class TorBoxError(Exception):
    """TorBox has refused something. `code` is its own name for the reason."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class StoredFile:
    torrent_id: int
    file_id: int
    name: str  # with the folders
    size: int


class TorBox:
    def __init__(self, http: httpx.AsyncClient, key: str) -> None:
        self._http = http
        self._key = key

    async def has_paid_plan(self) -> bool:
        """Raises `TorBoxError` if the key is wrong."""
        account = await self._call("GET", "/user/me")
        return isinstance(account, dict) and account.get("plan", _FREE_PLAN) != _FREE_PLAN

    async def cached(self, hashes: Collection[str]) -> dict[str, int]:
        """The size of those torrents that TorBox has."""
        found = await self._call(
            "POST", "/torrents/checkcached", params={"format": "list"}, json={"hashes": list(hashes)}
        )
        return {str(item["hash"]).lower(): int(item["size"]) for item in found or []}

    async def files(self, info_hash: str) -> list[StoredFile]:
        """The files of a torrent that TorBox has, or nothing. The tracker is not involved."""
        form = {
            "magnet": f"magnet:?xt=urn:btih:{info_hash}",
            "add_only_if_cached": "true",
            "allow_zip": "false",
            "details": "true",
        }
        try:
            added = await self._call("POST", "/torrents/createtorrent", data=form)
        except TorBoxError as error:
            if error.code == "DOWNLOAD_NOT_CACHED":
                return []
            raise
        torrent_id = int(added["torrent_id"])
        details = added.get("details")
        if not (details and details.get("files")):
            details = await self._call(
                "GET", "/torrents/myitem", params={"id": str(torrent_id), "bypass_cache": "true"}
            )
        return [
            StoredFile(torrent_id, int(file["id"]), str(file["name"]), int(file["size"]))
            for file in (details or {}).get("files") or []
        ]

    async def is_waiting_for(self, info_hash: str) -> bool:
        """Whether it is on the list of the account, but cannot be played: on its way, or failed."""
        unfinished = await self._call("GET", "/torrents/mylist", params={"cached": "false", "files": "false"})
        return any(str(item["hash"]).lower() == info_hash for item in unfinished or [])

    async def upload(self, torrent_file: bytes) -> None:
        """Gives TorBox a torrent to download. It does not wait for that, and does not tell how it ends."""
        form = {"allow_zip": "false"}
        files = {"file": ("file.torrent", torrent_file, "application/x-bittorrent")}
        request: dict[str, Any] = {"data": form, "files": files, "timeout": _UPLOAD_SECONDS}
        try:
            await self._call("POST", "/torrents/createtorrent", **request)
        except TorBoxError as error:
            if error.code != "ACTIVE_LIMIT":
                raise
            # They download and seed as many as the plan allows, so this one waits in their queue.
            form["as_queued"] = "true"
            await self._call("POST", "/torrents/createtorrent", **request)

    async def link(self, file: StoredFile) -> str:
        """Where the file can be read. It has to be opened within three hours."""
        # This is the only request where TorBox takes the key from the address.
        query = {"token": self._key, "torrent_id": str(file.torrent_id), "file_id": str(file.file_id)}
        return str(await self._call("GET", "/torrents/requestdl", params=query))

    async def _call(self, method: str, path: str, **request: Any) -> Any:
        response = await self._http.request(
            method, _API + path, headers={"Authorization": f"Bearer {self._key}"}, **request
        )
        try:
            answer = response.json()
        except ValueError:
            raise TorBoxError(f"HTTP {response.status_code}") from None
        if not isinstance(answer, dict) or not answer.get("success"):
            code = answer.get("error") if isinstance(answer, dict) else None
            raise TorBoxError(str(code or f"HTTP {response.status_code}"))
        return answer.get("data")
