"""Stands in for TorBox: knows the torrents that a test gives it, and notes what was asked."""

import json
import re
from collections.abc import Mapping

import httpx2 as httpx

KEY = "torbox-kulcs"


class FakeTorBox:
    def __init__(self) -> None:
        self.stored: dict[str, Mapping[str, bytes]] = {}  # the contents of the files, by info hash
        self.calls: list[str] = []
        self.uploads: list[bytes] = []
        self.plan = 1
        self.is_down = False
        self.is_full = False
        self.breaks_after: int | None = None  # the download gives only this many bytes

    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.url.host == "cdn.torbox.invalid":
            return self._download(request)
        path = request.url.path.removeprefix("/v1/api")
        self.calls.append(path)
        if self.is_down:
            return httpx.Response(502, text="Bad gateway")
        if request.headers.get("Authorization") != f"Bearer {KEY}":
            return _refuse("BAD_TOKEN", 401)
        match path:
            case "/user/me":
                return _answer({"plan": self.plan})
            case "/torrents/checkcached":
                wanted = json.loads(request.content)["hashes"]
                return _answer([{"hash": item} for item in wanted if item in self.stored])
            case "/torrents/createtorrent":
                return self._create(request.content)
            case "/torrents/requestdl":
                query = request.url.params
                assert query["token"] == KEY
                return _answer(f"https://cdn.torbox.invalid/{query['torrent_id']}/{query['file_id']}")
        return httpx.Response(404)

    def _create(self, form: bytes) -> httpx.Response:
        if b"application/x-bittorrent" in form:
            if self.is_full and b'name="as_queued"\r\n\r\ntrue' not in form:
                return _refuse("ACTIVE_LIMIT", 400)
            self.uploads.append(form)
            return _answer({"torrent_id": 99})
        found = re.search(rb"btih%3A([0-9a-f]{40})", form)
        assert found
        assert b"add_only_if_cached=true" in form
        info_hash = found[1].decode()
        if info_hash not in self.stored:
            return _refuse("DOWNLOAD_NOT_CACHED", 400)
        files = [
            {"id": number, "name": f"Mappa/{name}", "size": len(content)}
            for number, (name, content) in enumerate(self.stored[info_hash].items())
        ]
        number = list(self.stored).index(info_hash)
        return _answer({"torrent_id": number, "details": {"files": files}})

    def _download(self, request: httpx.Request) -> httpx.Response:
        _, torrent, file = request.url.path.split("/")
        content = list(list(self.stored.values())[int(torrent)].values())[int(file)]
        first, last = map(int, request.headers["Range"].removeprefix("bytes=").split("-"))
        part = content[first : last + 1]
        if self.breaks_after is not None:
            part, self.breaks_after = part[: self.breaks_after], 0
        return httpx.Response(206, stream=httpx.ByteStream(part))


def _answer(data: object) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "error": None, "detail": "", "data": data})


def _refuse(code: str, status: int) -> httpx.Response:
    return httpx.Response(status, json={"success": False, "error": code, "detail": "", "data": None})
