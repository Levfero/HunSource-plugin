"""The signed token of the playback links."""

from dataclasses import dataclass

from itsdangerous import BadSignature, URLSafeSerializer

from hunsource.core.errors import InvalidRequest


@dataclass(frozen=True, slots=True)
class Target:
    tracker_id: str
    torrent_id: str
    file_index: int


class LinkSigner:
    """Tokens never expire: the "Continue watching" list of the players uses old links.

    The format is the same as in StremHU Source, so with the same signing key the links issued
    there work here too.
    """

    def __init__(self, key: str) -> None:
        self._serializer = URLSafeSerializer(key, salt="stream-token")

    def sign(self, target: Target) -> str:
        token = self._serializer.dumps(
            {
                "indexer_id": target.tracker_id,
                "torrent_id": target.torrent_id,
                "file_index": target.file_index,
            }
        )
        return token.decode() if isinstance(token, bytes) else token

    def read(self, token: str) -> Target:
        try:
            data = self._serializer.loads(token)
            return Target(str(data["indexer_id"]), str(data["torrent_id"]), int(data["file_index"]))
        except (BadSignature, KeyError, TypeError, ValueError) as error:
            raise InvalidRequest("Érvénytelen lejátszási link.") from error
