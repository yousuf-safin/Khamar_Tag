# khamar_tag — খামার ট্যাগ

Livestock record-keeping for smallholder farms in Bangladesh.

A farmer tags each animal — a cow, a goat, a poultry flock — and logs what goes
in and what comes out: feed, weight, milk or eggs, vaccines, breeding. The app
turns that into the number that actually decides things, **cost and profit per
animal**. Every animal carries a QR code; scanning it opens a public, read-only
page a buyer can trust, with no app and no account. The farmer's costs and
margin never appear on that page.

The visual and behavioural spec is [`docs/prototype/khamar-tag-v2.html`](docs/prototype/khamar-tag-v2.html)
— open it in a browser to see the product this repository is rebuilding properly.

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

### Seeded farm

From phase 2 onward, `make seed` loads the prototype's six animals — Lalu,
Kali, Shanti, Chotu, Rani and the Shed 2 flock — with their real feed, weight
and production history, under one farmer account:

| phone | password |
|---|---|
| `01712345678` | `khamar123` |

## Screens

| Screen | Route | What it is for |
|---|---|---|
| Farm | `/` | The herd list, with today's feed cost, milk and eggs, and what is due |
| Animal | `/animals/[id]` | One record, five tabs: growth, feed & cost, milk or eggs, health, profit |
| Add | `/animals/new` | Four required fields, then a QR tag is generated |
| Money | `/money` | 30 days of feed, medicine and income across the farm |
| Sell | `/sell` | Listings, each showing the private floor price worth taking |
| Buyer | `/a/[tag]` | Public, no auth. Weight history, photos, vaccines, production. No costs. |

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

- `openapi-typescript` was listed in `apps/api/requirements-dev.txt` in the
  original brief. It is a Node package, not a Python one, so it lives in
  `apps/web` devDependencies instead and `make types` calls it from there.
- Everything else in `requirements.txt` / `requirements-dev.txt` resolved at the
  pinned version. JS dependencies use caret ranges with a committed lockfile.

## Build phases

1. ✅ **Scaffold** — workspaces, both apps booting, `/health`, docker postgres
2. ⬜ Data layer — models, first migration, seed of the six demo animals
3. ⬜ Services + tests — growth, costing, breeding, reporting
4. ⬜ API — auth, animals, reports, public buyer route, generated types
5. ⬜ Web shell — layout, bottom nav, tokens, herd list, login
6. ⬜ Animal detail — five tabs, four bottom sheets, optimistic updates
7. ⬜ Money, sell, public buyer page, QR generation and sharing
