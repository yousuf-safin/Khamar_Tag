# khamar_tag — খামার ট্যাগ

Livestock record-keeping for smallholder farms in Bangladesh.

A farmer tags each animal — a cow, a goat, a poultry flock — and logs what goes
in and what comes out: feed, weight, milk or eggs, vaccines, breeding. The app
turns that into the number that actually decides things, **cost and profit per
animal**. Every animal carries a QR code; scanning it opens a public, read-only
page a buyer can trust, with no app and no account. The farmer's costs and
margin never appear on that page.

The visual and behavioural spec is [`docs/prototype/khamar-tag-v2.html`](docs/prototype/khamar-tag-v2.html)
— open it in a browser to see the product this repository rebuilt properly.

Further reading: [ARCHITECTURE.md](docs/ARCHITECTURE.md) for why it is shaped
this way, [DATA_MODEL.md](docs/DATA_MODEL.md) for the tables and the rules they
protect, and [API.md](docs/API.md) for the endpoints with example payloads.

## Setup

```bash
make install     # python venv + pnpm workspace, copies the .env files
make dev         # postgres in docker, then api and web together
```

| | URL | |
|---|---|---|
| Web | http://localhost:3000 | Next.js 15, App Router |
| API | http://localhost:8000 | FastAPI |
| API docs | http://localhost:8000/docs | OpenAPI / Swagger |
| Health | http://localhost:8000/health | `{"status":"ok"}` |
| Postgres | localhost:5432 | `khamar` / `khamar` / `khamar_tag` |

Requirements: **Python 3.12**, **Node 20+**, **pnpm 9**, **Docker**.

> If `make migrate` reports `role "khamar" does not exist` while the container
> is healthy, something else already owns port 5432 — a Homebrew or Postgres.app
> install will shadow the container on `localhost`. Check with
> `lsof -nP -iTCP:5432 -sTCP:LISTEN`, and either stop it
> (`brew services stop postgresql@16`) or point `DATABASE_URL` at whichever
> server you mean.

### Using a hosted Postgres instead of docker

Put the provider's connection string in `apps/api/.env` **exactly as the
dashboard gives it** and skip docker entirely:

```
DATABASE_URL=postgresql://user:pw@ep-xxxx-pooler.region.aws.neon.tech/neondb?sslmode=require&channel_binding=require
```

The app normalises it (`app/core/config.py`): the scheme becomes
`postgresql+asyncpg`, and `sslmode` / `channel_binding` — which libpq
understands and asyncpg rejects outright — are turned into driver arguments
rather than left in the URL to raise `TypeError`. A `-pooler` host is
recognised as PgBouncer in transaction mode, so asyncpg's prepared-statement
cache is switched off; without that, the second query on a reused connection
fails.

Then `make migrate && make seed`, and `make dev-api` / `make dev-web` instead
of `make dev` (which would start a database you are not using).

Two things to know about a serverless branch: it suspends when idle, so the
first request afterwards waits for it to wake — hence `DB_CONNECT_TIMEOUT=30`
and `pool_pre_ping`. And Neon currently provisions **PostgreSQL 18**, not the
16 in `infra/docker-compose.yml`. The schema uses nothing version-specific and
the full suite passes against both, but they are not the same server.

### Seeded farm

`make seed` loads the prototype's six animals — Lalu, Kali, Shanti, Chotu,
Rani and the Shed 2 flock — plus the two young born on the farm, Moti and Kalo,
under one farmer account:

| phone | password |
|---|---|
| `01712345678` | `khamar123` |

The seed shifts the prototype's frozen history so the newest entry lands on
today, and repeats each animal's daily ration and milk across the reporting
window. The demo is therefore never stale, and the 30-day figures are a real
30 days rather than the two or three the prototype happened to list. Re-run
with `make seed` after `--reset` to reload it.

## Screens

| Screen | Route | What it is for |
|---|---|---|
| Farm | `/` | The herd list, with today's feed cost, milk and eggs, and what is due |
| Animal | `/animals/[id]` | One record, five tabs: growth, feed & cost, milk or eggs, health, profit |
| Add | `/animals/new` | Four required fields, then a QR tag is generated |
| Money | `/money` | 30 days of feed, medicine and income across the farm |
| Sell | `/sell` | Listings, each showing the private floor price worth taking |
| Buyer | `/a/[tag]` | Public, no auth, server-rendered. Weight history, photos, vaccines, production. No costs. |
| Sign in | `/login`, `/register` | Phone number and password |

## Commands

| | |
|---|---|
| `make install` | venv + pnpm install |
| `make dev` | postgres, api and web together |
| `make migrate` | apply Alembic migrations |
| `make seed` | load the demo farm |
| `make test` | pytest |
| `make lint` | ruff + tsc + eslint |
| `make types` | regenerate `apps/web/src/types/api.ts` from the OpenAPI schema |
| `make down` | stop docker services |

## Layout

```
apps/api      FastAPI, SQLAlchemy 2.0 async, Alembic, Postgres 16
apps/web      Next.js 15 App Router, React 19, Tailwind v4, TanStack Query v5
packages/config  shared tsconfig / prettier / eslint base
infra         docker-compose (postgres, api, web)
docs          architecture, data model, API, and the original prototype
scripts       dev, seed, type generation
```

Arithmetic on money and weights lives in `apps/api/app/services/`, tested there,
and is mirrored in `apps/web/src/lib/calc.ts` **only** for optimistic display.
Money is BDT, stored `numeric(12,2)`, never a float, always rounded for display.

## Notes on dependency versions

Three substitutions against the original brief, all forced rather than chosen:

- **`openapi-typescript`** was listed in `apps/api/requirements-dev.txt`. It is
  a Node package, not a Python one, so it lives in `apps/web` devDependencies
  and `make types` calls it from there.
- **`sqlalchemy` → `sqlalchemy[asyncio]`**, same pinned `2.0.43`. The async
  engine needs `greenlet`, which only the extra pulls in.
- **`bcrypt==4.0.1`** added alongside `passlib[bcrypt]==1.7.4`. passlib 1.7.4
  reads `bcrypt.__about__`, which bcrypt 4.1 removed; 4.0.1 is the last release
  it can read.

Everything else resolved at the pinned version. JS dependencies use caret
ranges with a committed lockfile.

## Business rules

Every calculation lives in `apps/api/app/services/` and is unit-tested there.

| | Where | Test |
|---|---|---|
| ADG, and the species floor that flags a stalling animal | `growth.py` | `test_growth.py` |
| Cost per kg of gain — `None`, never a division by zero | `costing.py` | `test_costing.py` |
| 30-day P&L; a fattening animal is negative by design | `costing.py` | `test_costing.py` |
| Lifetime cost and margin — **farm-private, never public** | `costing.py` | `test_api_public.py` |
| Gestation, the lactation state machine, lay rate | `breeding.py` | `test_breeding.py` |
| Alerts: vaccine 10 days, delivery 45 days, weigh-in 35 days | `reporting.py` | `test_api_animals.py` |

A flock is one row with `head_count > 1`: lay rate divides by it, and cost per
kg of gain multiplies by it, because a weigh-in is one bird and the feed bill
is all sixty.

## State

All seven phases are built. 115 tests pass; `ruff`, `tsc`, `eslint` and
`next build` are clean. First-load JS is under 135 kB on every route.

What is deliberately left as a stub, and where:

- **Photo capture.** The API, storage backend and `photos` table are complete;
  the camera button in the web app raises a toast.
- **Offline sync queue.** The schema and API are shaped for it — client-side
  UUIDs, snapshot costs, idempotent daily production — but the queue itself is
  not written. See ARCHITECTURE.md.
- **S3 storage.** `LocalStorage` is live; `S3Storage` raises
  `NotImplementedError` so the shape of the swap is visible.
- **Print.** Raises a toast. The QR PNG it would print is already served at
  `/api/v1/public/animals/{tag}/qr.png`.
