"""Connection strings are pasted from dashboards, not hand-written.

`Settings.sqlalchemy_url` and `Settings.db_connect_args` exist so that a URL
copied out of Neon, Supabase or Heroku works unedited. These tests pin the
three things that otherwise break at runtime: the driver, the libpq-only
parameters asyncpg refuses, and the PgBouncer prepared-statement rule.
"""

from urllib.parse import parse_qsl, urlsplit

import pytest

from app.core.config import Settings

NEON = (
    "postgresql://neondb_owner:secret@ep-polished-bread-b3iaguzl-pooler"
    ".c-4.ap-southeast-1.aws.neon.tech/neondb"
    "?sslmode=require&channel_binding=require"
)
LOCAL = "postgresql+asyncpg://khamar:khamar@localhost:5432/khamar_tag"
SQLITE = "sqlite+aiosqlite:///:memory:"


def settings_for(url: str) -> Settings:
    return Settings(database_url=url, _env_file=None)


# --- the driver ---------------------------------------------------------


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_a_bare_postgres_scheme_becomes_asyncpg(scheme):
    url = settings_for(f"{scheme}://u:p@host/db").sqlalchemy_url
    assert url.startswith("postgresql+asyncpg://")


def test_an_explicit_driver_is_left_alone():
    assert settings_for(LOCAL).sqlalchemy_url == LOCAL


def test_sqlite_is_untouched():
    s = settings_for(SQLITE)
    assert s.sqlalchemy_url == SQLITE
    assert s.is_postgres is False
    # asyncpg arguments would be meaningless, and aiosqlite would reject them.
    assert s.db_connect_args == {}


# --- the parameters asyncpg refuses -------------------------------------


def test_libpq_only_parameters_are_stripped_from_the_url():
    """asyncpg raises TypeError on sslmode; leaving it in the URL is a crash."""
    url = settings_for(NEON).sqlalchemy_url
    assert urlsplit(url).query == ""
    assert "sslmode" not in url
    assert "channel_binding" not in url


def test_the_rest_of_the_url_survives_intact():
    parsed = urlsplit(settings_for(NEON).sqlalchemy_url)
    assert parsed.username == "neondb_owner"
    assert parsed.password == "secret"
    assert parsed.hostname.endswith(".aws.neon.tech")
    assert parsed.path == "/neondb"


def test_a_parameter_asyncpg_understands_is_kept():
    url = settings_for("postgresql://u:p@host/db?search_path=public").sqlalchemy_url
    assert dict(parse_qsl(urlsplit(url).query)) == {"search_path": "public"}


# --- what the stripped parameters turn into -----------------------------


def test_sslmode_becomes_a_driver_argument():
    assert settings_for(NEON).db_connect_args["ssl"] == "require"


@pytest.mark.parametrize("mode", ["require", "verify-ca", "verify-full"])
def test_every_ssl_requiring_mode_is_carried_over(mode):
    s = settings_for(f"postgresql://u:p@host/db?sslmode={mode}")
    assert s.db_connect_args["ssl"] == mode


def test_a_mode_that_does_not_require_ssl_is_not_carried_over():
    s = settings_for("postgresql://u:p@host/db?sslmode=disable")
    assert "ssl" not in s.db_connect_args


def test_neon_gets_ssl_even_with_no_sslmode_in_the_url():
    s = settings_for("postgresql://u:p@ep-x.region.aws.neon.tech/neondb")
    assert s.db_connect_args["ssl"] == "require"


def test_a_plain_local_database_is_not_forced_onto_ssl():
    assert "ssl" not in settings_for(LOCAL).db_connect_args


# --- PgBouncer ----------------------------------------------------------


def test_a_pooled_host_switches_off_the_prepared_statement_cache():
    """PgBouncer in transaction mode gives the next query a different backend,
    so a server-side prepared statement from the last one is not there."""
    s = settings_for(NEON)
    assert s.is_pooled_endpoint is True
    assert s.db_connect_args["prepared_statement_cache_size"] == 0


def test_a_direct_neon_host_keeps_the_cache():
    s = settings_for("postgresql://u:p@ep-x.region.aws.neon.tech/neondb?sslmode=require")
    assert s.is_pooled_endpoint is False
    assert "prepared_statement_cache_size" not in s.db_connect_args


def test_the_connect_timeout_is_always_set():
    """A suspended serverless branch has to wake before it can answer."""
    assert settings_for(NEON).db_connect_args["timeout"] == 30
    assert settings_for(LOCAL).db_connect_args["timeout"] == 30
