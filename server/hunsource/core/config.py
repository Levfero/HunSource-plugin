"""What has to be known before the start, from environment variables (HUNSOURCE_*).

Everything else is set on the web interface, see `core/settings.py`.
"""

import secrets
from pathlib import Path

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict

# In the data folder. The backups contain these too.
DATABASE = "hunsource.db"
SIGNING_KEY = "signing.key"
CERTIFICATES = "tls"


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HUNSOURCE_", env_ignore_empty=True, extra="ignore")

    data_dir: Path = Path("data")
    port: int = Field(default=7070, ge=1, le=65535)
    https_port: int = Field(default=7443, ge=1, le=65535)  # only used if HTTPS is turned on
    # Only behind a proxy that hides where the request was sent; otherwise the server sees its own address.
    public_url: HttpUrl | None = None
    torrent_listen: str = "0.0.0.0:6881,[::]:6881"
    # The built web interface; without it the server still works, only has no pages.
    web_dir: Path = Path(__file__).parents[3] / "web" / "dist"

    @property
    def base_url(self) -> str | None:
        return str(self.public_url).rstrip("/") if self.public_url else None

    @property
    def database_path(self) -> Path:
        return self.data_dir / DATABASE

    @property
    def log_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def signing_key_file(self) -> Path:
        return self.data_dir / SIGNING_KEY

    @property
    def certificates_dir(self) -> Path:
        return self.data_dir / CERTIFICATES

    def signing_key(self) -> str:
        """The key that signs the playback links; created on the first start, and must not change later."""
        path = self.signing_key_file
        if path.exists() and (key := path.read_text(encoding="utf-8").strip()):
            return key
        # A full disk or a power failure can leave an empty file behind, and anybody could sign with that.
        self.data_dir.mkdir(parents=True, exist_ok=True)
        path.touch(mode=0o600)
        key = secrets.token_urlsafe(48)
        path.write_text(key, encoding="utf-8")
        return key
