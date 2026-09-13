-- Runs once, the first time the postgres volume is created.
-- Schema itself is owned by Alembic; this file only prepares the database.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";   -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS "citext";     -- case-insensitive phone/text lookups

-- Bangla names and breeds sort and compare correctly under the default
-- UTF-8 collation; nothing extra is needed for them.
