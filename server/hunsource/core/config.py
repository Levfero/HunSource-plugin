"""Settings from environment variables (HUNSOURCE_*). Generated values are kept in the data folder."""

import secrets
from pathlib import Path

from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HUNSOURCE_", extra="ignore")

    data_dir: Path = Path("data")
    port: int = Field(default=7070, ge=1, le=65535)
    # The address where players reach the server; it goes into the playback links.
    public_url: HttpUrl = HttpUrl("http://127.0.0.1:7070")
    # Offers the subtitle of another torrent if the watched one has none. That torrent has to be seeded too.
    borrow_subtitles: bool = False
    tmdb_api_key: SecretStr | None = None  # optional; helps with Hungarian shows
    torrent_listen: str = "0.0.0.0:6881,[::]:6881"
    # How long a torrent is kept and seeded after it was last watched. While the tracker still requires
    # seeding, it is kept regardless.
    keep_days: int = Field(default=14, ge=3)
    max_storage_gb: int | None = Field(default=None, ge=1)

    @property
    def base_url(self) -> str:
        return str(self.public_url).rstrip("/")

    @property
    def database_path(self) -> Path:
        return self.data_dir / "hunsource.db"

    @property
    def storage_limit(self) -> int | None:
        return self.max_storage_gb * 1024**3 if self.max_storage_gb else None

    def signing_key(self) -> str:
        """The key that signs the playback links; created on the first start, and must not change later."""
        path = self.data_dir / "signing.key"
        if not path.exists():
            self.data_dir.mkdir(parents=True, exist_ok=True)
            path.touch(mode=0o600)
            path.write_text(secrets.token_urlsafe(48), encoding="utf-8")
        return path.read_text(encoding="utf-8").strip()
