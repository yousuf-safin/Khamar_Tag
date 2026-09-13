"""Application settings, read once from the environment."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

API_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(API_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "khamar_tag API"
    environment: str = "development"
    debug: bool = True

    database_url: str = "postgresql+asyncpg://khamar:khamar@localhost:5432/khamar_tag"

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 43200  # 30 days — farmers should not be logged out in the field

    # Where the QR code points. The buyer page lives on the web app, not the API.
    public_base_url: str = "http://localhost:3000"

    media_root: Path = Field(default=Path("./media"))

    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def media_path(self) -> Path:
        p = self.media_root
        return p if p.is_absolute() else (API_DIR / p).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
