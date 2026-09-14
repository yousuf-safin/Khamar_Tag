"""Application settings, read once from the environment."""

from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit, urlunsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

API_DIR = Path(__file__).resolve().parents[2]

# libpq understands these; asyncpg does not, and raises TypeError on each.
# A connection string copied from Neon, Supabase or Heroku carries them, so we
# read what they mean and drop them rather than making people hand-edit the URL.
LIBPQ_ONLY_PARAMS = frozenset(
    {
        "sslmode",
        "channel_binding",
        "sslrootcert",
        "sslcert",
        "sslkey",
        "connect_timeout",
        "target_session_attrs",
        "options",
        "application_name",
        "gssencmode",
    }
)

SSL_REQUIRED_MODES = frozenset({"require", "verify-ca", "verify-full"})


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
    def cors_origin_regex(self) -> str | None:
        """In development, accept the same machine under any name or port.

        `localhost:3000` and `127.0.0.1:3000` are different origins to a
        browser, and Next also advertises a LAN address so the app can be
        opened from a phone. Blocking those makes `fetch` throw, which the web
        client can only report as "no connection" — a confusing way to say
        "your origin is not on the allowlist". Production still uses the
        explicit CORS_ORIGINS list and nothing else.
        """
        if self.environment != "development":
            return None
        return (
            r"^http://("
            r"localhost"
            r"|127\.0\.0\.1"
            r"|\[::1\]"
            r"|10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
            r"|192\.168\.\d{1,3}\.\d{1,3}"
            r"|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}"
            r")(:\d+)?$"
        )

    # Per attempt, not per request — database.py retries across the host's
    # other addresses. Short enough that a filtered or unroutable address is
    # abandoned quickly, long enough for a suspended serverless branch to wake.
    db_connect_timeout: int = 10

    @property
    def _db_parts(self) -> tuple[str, dict[str, str]]:
        """The URL split into (asyncpg URL, the libpq params we stripped off)."""
        split = urlsplit(self.database_url)

        # Only Postgres URLs are rewritten. Round-tripping anything else
        # through urlunsplit is not safe: a host-less URL such as
        # `sqlite+aiosqlite:///./dev.db` comes back with a slash missing.
        if not split.scheme.startswith(("postgres", "postgresql")):
            return self.database_url, {}

        params = dict(parse_qsl(split.query))
        scheme = "postgresql+asyncpg" if "+" not in split.scheme else split.scheme

        kept = {k: v for k, v in params.items() if k not in LIBPQ_ONLY_PARAMS}
        query = "&".join(f"{k}={v}" for k, v in kept.items())
        return urlunsplit((scheme, split.netloc, split.path, query, "")), params

    @property
    def sqlalchemy_url(self) -> str:
        """What the engine and Alembic should actually be given.

        Accepts a connection string pasted straight from a provider dashboard:
        `postgresql://…?sslmode=require` becomes `postgresql+asyncpg://…` with
        the SSL requirement carried over into `db_connect_args` instead.
        """
        return self._db_parts[0]

    @property
    def is_postgres(self) -> bool:
        return self.sqlalchemy_url.startswith("postgresql")

    @property
    def is_pooled_endpoint(self) -> bool:
        """Neon's `-pooler` host is PgBouncer in transaction mode.

        Server-side prepared statements do not survive that, so the asyncpg
        cache has to be switched off — see `db_connect_args`.
        """
        host = urlsplit(self.sqlalchemy_url).hostname or ""
        return "-pooler" in host or "pgbouncer" in host

    @property
    def db_connect_args(self) -> dict[str, object]:
        """Driver arguments the URL could not carry."""
        if not self.is_postgres:
            return {}

        _, params = self._db_parts
        args: dict[str, object] = {"timeout": self.db_connect_timeout}

        sslmode = params.get("sslmode")
        if sslmode in SSL_REQUIRED_MODES:
            # asyncpg takes the mode as a string and does the rest. Note that
            # `channel_binding=require` is dropped: asyncpg still authenticates
            # with SCRAM, it just cannot enforce binding from the client.
            args["ssl"] = sslmode
        elif sslmode is None and ".neon.tech" in (urlsplit(self.sqlalchemy_url).hostname or ""):
            args["ssl"] = "require"

        if self.is_pooled_endpoint:
            args["prepared_statement_cache_size"] = 0

        return args

    @property
    def media_path(self) -> Path:
        p = self.media_root
        return p if p.is_absolute() else (API_DIR / p).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
