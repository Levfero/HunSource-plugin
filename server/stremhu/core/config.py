"""Beállítások környezeti változókból (STREMHU_*). Ami hiányzik és generálható, azt az adatmappa őrzi."""

import secrets
from pathlib import Path

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="STREMHU_", extra="ignore")

    data_dir: Path = Path("data")
    port: int = Field(default=7070, ge=1, le=65535)
    # Ezen a címen érik el a lejátszók a szervert; ez kerül a lejátszási linkekbe.
    public_url: HttpUrl = HttpUrl("http://127.0.0.1:7070")
    torrent_listen: str = "0.0.0.0:6881,[::]:6881"
    # Ennyi ideig marad meg és seedel egy torrent az utolsó nézés után. Amíg a tracker szerint seedelni
    # kell, addig ettől függetlenül megmarad.
    keep_days: int = Field(default=14, ge=3)
    max_storage_gb: int | None = Field(default=None, ge=1)

    @property
    def base_url(self) -> str:
        return str(self.public_url).rstrip("/")

    @property
    def database_path(self) -> Path:
        return self.data_dir / "stremhu.db"

    @property
    def storage_limit(self) -> int | None:
        return self.max_storage_gb * 1024**3 if self.max_storage_gb else None

    def signing_key(self) -> str:
        """A lejátszási linkek aláírókulcsa; első induláskor jön létre, és később nem változhat."""
        path = self.data_dir / "signing.key"
        if not path.exists():
            self.data_dir.mkdir(parents=True, exist_ok=True)
            path.touch(mode=0o600)
            path.write_text(secrets.token_urlsafe(48), encoding="utf-8")
        return path.read_text(encoding="utf-8").strip()
