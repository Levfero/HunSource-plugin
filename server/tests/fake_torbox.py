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
        self.unfinished: list[str] = []  # the info hashes of what it is downloading, or has failed with
        self.uploads: list[bytes] = []  # the forms with the .torrent files in them
        self.refuses_with: str | None = None  # the answer to an upload that is not for its queue
        self.deleted: set[str] = set()  # by number: the user has removed them from the account
        self.plan = 1
        self.is_down = False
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
                return _answer(
                    [{"hash": item, "size": self._size(item)} for item in wanted if item in self.stored]
                )
            case "/torrents/mylist":
                assert request.url.params["cached"] == "false"
                return _answer([{"hash": item} for item in self.unfinished])
            case "/torrents/createtorrent":
                return self._create(request)
            case "/torrents/requestdl":
                query = request.url.params
                assert query["token"] == KEY
                if query["torrent_id"] in self.deleted:
                    return _refuse("ITEM_NOT_FOUND", 404)
                return _answer(f"https://cdn.torbox.invalid/{query['torrent_id']}/{query['file_id']}")
        return httpx.Response(404)

    def _size(self, info_hash: str) -> int:
        return sum(len(content) for content in self.stored[info_hash].values())

    def _create(self, request: httpx.Request) -> httpx.Response:
        form = request.content
        if b"application/x-bittorrent" in form:
            if request.extensions["timeout"]["read"] <= 10:  # it has taken longer than this to answer
                raise httpx.ReadTimeout("slow")
            if self.refuses_with and b'name="as_queued"\r\n\r\ntrue' not in form:
                return _refuse(self.refuses_with, 429)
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
        self.deleted.discard(str(number))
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
