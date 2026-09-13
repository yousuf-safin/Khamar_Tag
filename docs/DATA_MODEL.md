# Data model

Written for engineers joining the project.

Thirteen tables. Every one carries `id` (UUID), `created_at` and `updated_at`;
every row a farm owns reaches its farm through `farm_id` or through its animal.

```
users ──< farms ──< animals ──< weight_entries
                 │           ├─< feed_entries >── feed_items ──< feed_price_history
                 │           ├─< production_entries
                 │           ├─< health_records
                 │           ├─< breeding_records
                 │           ├─< photos
                 │           ├─< listings
                 │           └─  sales (0..1)
                 └──< feed_items
```

## The three rules the schema exists to protect

**1. UUIDs come from the client.** Every create endpoint accepts an `id`. An
entry made in a shed with no signal keeps its identity when it syncs, so
replaying it writes the same row rather than a second one.

**2. A cost is a snapshot.** `feed_entries.cost` and
`production_entries.unit_price` are written once, from the price current that
day, and never recomputed. Changing a feed price today must not rewrite last
month's spending.

**3. Money is `numeric(12,2)`, never a float.** Quantities are
`numeric(10,3)`. Both are `Decimal` in Python end to end — see
`app/models/types.py` — and are rounded only for display.

---

## users

| column | type | notes |
|---|---|---|
| phone | varchar(20), unique | The identity. Normalised to `01XXXXXXXXX` on the way in, so `+8801712345678` and `01712345678` are one account. |
| password_hash | varchar(255) | bcrypt via passlib |
| name | varchar(120) | Shown to buyers as the seller's name — the only user field that is ever public |
| district, upazila | varchar(80) | District is public; upazila is not |
| is_active | bool | A disabled account cannot sign in |

## farms

One per farmer today. The column exists so a second costs nothing later.

| column | notes |
|---|---|
| owner_id → users | `ON DELETE CASCADE` |
| name, district, upazila | District falls back to the owner's on the buyer page |

`created_at` is shown publicly as "keeping records since", which is part of
what makes a seller credible.

## animals

The record everything else hangs off.

| column | type | notes |
|---|---|---|
| farm_id → farms | | unique together with `tag` |
| tag | varchar(20) | `CW-0142`, `GT-0027`, `HN-0310`. Generated per farm per species by `services/qr.py`; a farm may also supply its own. **Unique per farm, not globally.** |
| name | varchar(80) | |
| species | `cow` \| `goat` \| `hen` | |
| breed | varchar(120) | |
| sex | `male` \| `female` | Only females get a breeding record |
| date_of_birth | date | Nullable — a bought animal's age is often a guess |
| **head_count** | int, default 1 | **>1 makes the row a flock.** Sixty birds, one record. Lay rate is eggs/day ÷ head_count, and cost per kg of gain multiplies the per-bird gain by it — a weigh-in is one bird, the feed bill is all sixty |
| purchase_date, purchase_price | date, numeric(12,2) | Null for an animal born on the farm. **Farm-private.** |
| status | `active` \| `sold` \| `dead` \| `archived` | Deleting archives. A record with history in it is evidence |
| mother_id → animals | | Nullable self-reference. A calf born here links back |

## weight_entries

| column | notes |
|---|---|
| animal_id, recorded_on, weight_kg | For a flock this is the weight of **one bird** |
| note | |

Two weigh-ins make a rate; one a month is the ask. After 35 days with none, an
alert fires.

## feed_items, feed_price_history, feed_entries

**`feed_items` is per farm.** Bazar rates differ by district and move week to
week, so each farm gets its own copy of the default catalogue at registration
and edits its own prices. Eight rows, seeded from `core/constants.py`.

| feed_items | notes |
|---|---|
| farm_id → farms | |
| name_en, name_bn | Both shown — "Rice bran / কুঁড়া" |
| price_per_kg | numeric(12,2). The **current** rate |
| is_active | Retired feeds stop appearing without breaking old entries |

`feed_price_history` (feed_item_id, price_per_kg, effective_from) records every
change. Editing a price writes a row here and leaves every past entry alone.

| feed_entries | notes |
|---|---|
| animal_id, fed_on, feed_item_id | `feed_item_id` is `ON DELETE SET NULL` — the cost survives the catalogue |
| quantity_kg | numeric(10,3) |
| **cost** | **Snapshot.** quantity × the price on the day. Never recomputed |

## production_entries

| column | notes |
|---|---|
| animal_id, recorded_on | |
| kind | `milk` \| `egg`. Inferred from species when the client omits it |
| quantity | Litres for milk, a count for eggs. For a flock, the whole flock's eggs |
| unit_price | **Snapshot**, ৳72/L or ৳12/egg by default |

**Unique on `(animal_id, recorded_on, kind)`.** Posting the same day twice
replaces rather than adds — a farmer correcting a typo expects a correction,
and a replayed offline entry must not double the month.

## health_records

| column | notes |
|---|---|
| animal_id, occurred_on | |
| kind | `vaccine` \| `deworming` \| `treatment` \| `checkup` |
| title, notes | Title is public; notes and cost are not |
| cost | **Farm-private** |
| **next_due_on** | date, indexed. The only field the alert list reads. The prototype parsed this out of free text — a real schema is exactly what fixes that |

## breeding_records

A **history**, not one mutable status. The newest row is the current state;
the old ones are why a buyer can see that a cow has calved three times, which
is most of what she is worth.

| column | notes |
|---|---|
| state | `dry` \| `pregnant` \| `lactating` \| `laying` |
| mated_on | |
| expected_delivery_on | Computed on save by `services/breeding.py`, stored so a query can sort by it |
| delivered_on, offspring_count | |

The state machine (`services/breeding.next_state`):

```
dry ──mated──> pregnant ──delivered──> lactating ──mated──> pregnant
hen: always laying — nothing moves it
```

A cow is routinely mated again while still in milk, so a mating date on a
lactating animal moves her back to pregnant rather than being rejected.

## photos

| column | notes |
|---|---|
| taken_on, **month_key** | `YYYY-MM`. The grid groups by it — one photo a month is the whole feature |
| storage_path | Opaque key for the `StorageBackend`. Never shown |
| is_cover | At most one per animal |

## listings, sales

The asking price lives on `listings`, not on `animals`, so delisting and
relisting at a different price leaves a trail.

| listings | notes |
|---|---|
| asking_price | **Public.** The one price a buyer sees |
| listed_at, delisted_at | |
| status | `active` \| `sold` \| `withdrawn`. At most one `active` per animal |

`sales` (unique on animal_id): sold_on, sale_price, buyer_name, buyer_phone.
All farm-private.

---

## What is public and what is not

`schemas/public.py` is the enforcement point: it has no field for anything in
the right-hand column, so a careless presenter cannot leak it.

| Public — `/public/animals/{tag}` | Farm-private, always |
|---|---|
| tag, name, species, breed, sex, age | purchase_price, purchase_date |
| head_count | feed_entries.cost and every total built from it |
| full weight history, weigh-in count | health_records.cost |
| photo months and URLs | cost per kg of gain, cost per kg live |
| vaccine dates, kinds and titles | lifetime cost, margin at asking price |
| production per day, offspring count | the 30-day P&L |
| expected delivery date | the farmer's phone number, upazila, ids |
| asking price | sales, buyer contact |
| seller's **name and district only** | |

`tests/test_api_public.py` asserts the exact field set of the response, walks
it for forbidden keys, and greps the raw body for forbidden values in case one
gets renamed on the way out.
