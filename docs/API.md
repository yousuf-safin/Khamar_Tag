# API

Written for engineers joining the project.

Base URL `http://localhost:8000/api/v1`. Interactive schema at `/docs`;
`make types` regenerates `apps/web/src/types/api.ts` from it.

- Every field name on the wire is **snake_case**. The web app reads it as-is.
- Every amount is a **decimal string**, never a JSON number: `"168000.00"`.
- Auth is `Authorization: Bearer <jwt>` on everything except `/public/*`.
- Every create endpoint accepts a client-generated `id`, so an entry made
  offline keeps its identity when it syncs.
- Errors are `{"detail": "..."}`; 422 carries FastAPI's validation list.

---

## Auth

### `POST /auth/register` → 201

Creates the user, the farm, and the farm's own copy of the eight-item feed
catalogue in one transaction — a farm with no feed prices cannot log feed.

```json
{ "phone": "01712345678", "password": "khamar123", "name": "Rahima Khatun",
  "farm_name": "Trishal Khamar", "district": "Mymensingh", "upazila": "Trishal" }
```
```json
{ "access_token": "eyJhbGci...", "token_type": "bearer", "expires_in": 2592000 }
```

`409` if the phone is taken. Phone numbers are normalised, so
`+8801712345678`, `01712345678` and `01712-345678` are one account.

### `POST /auth/login` → 200

Same token shape. `401 "Wrong phone number or password"` either way — the API
does not confirm which numbers are registered.

### `GET /auth/me` → 200

```json
{ "user": { "id": "...", "phone": "01712345678", "name": "Rahima Khatun",
            "district": "Mymensingh", "upazila": "Trishal", "is_active": true },
  "farm": { "id": "...", "name": "Trishal Khamar", "district": "Mymensingh",
            "upazila": "Trishal" } }
```

---

## Animals

### `GET /animals` → 200

Filters: `?species=cow|goat|hen`, `?sex=male|female`,
`?status=active|sold|dead|archived` (default `active`), `?for_sale=true|false`.

One row per animal, carrying everything the herd list draws:

```json
[{ "id": "7bc88345-...", "tag": "CW-0142", "name": "Lalu", "species": "cow",
   "breed": "Sahiwal", "sex": "male", "age_days": 677, "head_count": 1,
   "status": "active", "purchase_price": "96000.00", "purchase_date": "2026-03-04",
   "latest_weight_kg": "372.000", "latest_weight_on": "2026-09-07",
   "adg": "0.8621", "below_normal": false,
   "feed_cost_per_day": "261.00", "production_per_day": "0.000",
   "production_kind": null, "breeding_state": null,
   "for_sale": true, "asking_price": "168000.00",
   "photo_months": ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09"],
   "public_url": "http://localhost:3000/a/CW-0142" }]
```

### `POST /animals` → 201

Only `name`, `species` and `sex` are required. The tag and its QR are
generated; `weight_kg` is saved as the first weigh-in; a female gets a breeding
record (`dry`, or `laying` for poultry).

```json
{ "name": "Lalu", "species": "cow", "sex": "male", "breed": "Sahiwal",
  "date_of_birth": "2024-11-02", "weight_kg": "238", "purchase_price": "96000" }
```

Returns the full `AnimalDetail`. `409` if a supplied `tag` is already used on
this farm.

### `GET /animals/{id}` → 200

The whole record in one request — the five tabs switch without a round trip.
Adds to the row above:

```json
{ "growth": { "latest_kg": "372.000", "first_kg": "238.000", "first_on": "2026-04-07",
              "total_gain_kg": "134.000", "days_on_record": 153, "adg": "0.8621",
              "normal_low": "0.45", "normal_high": "0.75", "below_normal": false,
              "weigh_in_count": 6, "days_since_weighing": 6, "needs_weighing": false },
  "pnl": { "days": 30, "feed_cost": "8091.00", "medicine_cost": "0.00",
           "income": "0.00", "net": "-8091.00", "is_fattening": true },
  "cost_per_kg_gain": "222.04",
  "lifetime_cost": "127950.00", "lifetime_feed_cost": "31320.00",
  "lifetime_medicine_cost": "630.00", "lifetime_days": 193,
  "cost_per_kg_live": "343.95", "profit_at_asking_price": "40050.00",
  "breeding": null, "offspring": [] }
```

`cost_per_kg_gain` is `null` when the animal has fewer than two weigh-ins, did
not gain, or has no feed logged inside the weighed period — never a division by
zero. `is_fattening` means *no milk or eggs*: a negative `net` is expected
every month and the UI must not call it a loss.

### `PATCH /animals/{id}` → 200 · `DELETE /animals/{id}` → 204

Delete sets `status = archived`. The record and its history survive.

---

## Logging the four things

### `GET|POST /animals/{id}/weights`

```json
{ "weight_kg": "372", "recorded_on": "2026-09-04", "note": null }
```
`recorded_on` defaults to today. For a flock this is the weight of **one bird**.

### `GET|POST /animals/{id}/feed`

```json
{ "feed_item_id": "…", "quantity_kg": "3" }
```
```json
{ "id": "…", "fed_on": "2026-09-13", "feed_item_id": "…",
  "feed_name_en": "Rice bran", "feed_name_bn": "কুঁড়া",
  "quantity_kg": "3.000", "cost": "114.00" }
```

`cost` is the server's snapshot of quantity × the farm's current price. Send
`cost` explicitly only to record what was actually paid. `404` if the feed item
belongs to another farm.

### `GET|POST|PATCH /feed-items`

The farm's own catalogue. `PATCH` with a new `price_per_kg` writes a
`feed_price_history` row effective today and **leaves every past entry alone**.

### `GET|POST /animals/{id}/production`

```json
{ "quantity": "8.5" }
```
```json
{ "recorded_on": "2026-09-13", "kind": "milk",
  "quantity": "8.500", "unit_price": "72.00", "value": "612.00" }
```

`kind` and `unit_price` default from the species (৳72/L, ৳12/egg). Posting the
same day twice **replaces** — see the unique constraint in DATA_MODEL.md.

### `GET|POST /animals/{id}/health`

```json
{ "kind": "vaccine", "title": "FMD first dose", "occurred_on": "2026-03-10",
  "cost": "450", "next_due_on": "2026-09-10" }
```

`next_due_on` is what `/reports/alerts` reads.

### `GET|PUT /animals/{id}/breeding`

`PUT` because there is only ever one current state; it appends a new history
row and returns the current status.

```json
{ "mated_on": "2026-04-18" }
```
```json
{ "state": "pregnant", "mated_on": "2026-04-18",
  "expected_delivery_on": "2027-01-26", "days_to_delivery": 138,
  "delivery_alert": false, "offspring_count": 0, "lay_rate_percent": null }
```

The state machine has the last word: a mating date produces `pregnant`, a
delivery date produces `lactating`, and a flock stays `laying`. `400` for a
male.

### `GET|POST /animals/{id}/photos`

`POST` is `multipart/form-data`: `file` (JPEG/PNG/WebP, ≤ 8 MB), optional
`taken_on` and `is_cover`. Returns `{ "month_key": "2026-09", "url": "/media/…" }`.

---

## Selling

### `GET /listings` → 200

The same `AnimalOut` rows as `/animals`, filtered to what is listed.

### `POST /animals/{id}/listing` → 201

```json
{ "asking_price": "168000" }
```

Posting again changes the price rather than stacking listings. Returns the full
`AnimalDetail`, so `profit_at_asking_price` comes back with it.

### `DELETE /animals/{id}/listing` → 200

Withdraws it. `404` if it was not listed.

---

## Reports

### `GET /reports/summary?days=30` → 200

```json
{ "days": 30, "as_of": "2026-09-13", "animal_count": 8,
  "feed_cost": "44206.00", "medicine_cost": "1300.00",
  "income": "37893.60", "net": "-7612.40",
  "milk_litres": "299.800", "egg_count": "1359.000", "feed_share_percent": 97,
  "per_animal": [{ "animal_id": "…", "tag": "CW-0143", "name": "Kali",
                   "species": "cow", "feed_cost": "10478.00",
                   "medicine_cost": "0.00", "income": "18878.40",
                   "net": "8400.40", "is_fattening": false,
                   "production_per_day": "8.786", "production_kind": "milk" }],
  "feed_prices": [{ "id": "…", "name_en": "Rice bran",
                    "name_bn": "কুঁড়া", "price_per_kg": "38.00" }] }
```

### `GET /reports/alerts` → 200

Overdue first, then soonest.

```json
{ "as_of": "2026-09-13", "count": 7,
  "alerts": [{ "animal_id": "…", "tag": "CW-0142", "name": "Lalu",
               "kind": "vaccine", "message": "FMD first dose due 2026-09-13",
               "due_on": "2026-09-13", "overdue": false }] }
```

`kind` is `vaccine` (10 days out), `delivery` (45 days out), `weigh_in` (35
days with no weight) or `growth` (gaining below the species floor).

### `GET /reports/herd-stats` → 200

The four tiles: `animal_count`, `feed_cost_today`, `milk_litres_today`,
`egg_count_today`.

---

## Public — no auth

### `GET /public/animals/{tag}` → 200

What opens when the QR is scanned. **No token, and no farm-private number.**

```json
{ "tag": "CW-0142", "name": "Lalu", "species": "cow", "breed": "Sahiwal",
  "sex": "male", "date_of_birth": "2024-11-02", "age_days": 677, "head_count": 1,
  "latest_weight_kg": "372.000", "latest_weight_on": "2026-09-07",
  "weigh_in_count": 6,
  "weight_history": [{ "recorded_on": "2026-04-07", "weight_kg": "238.000" }],
  "photo_months": ["2026-05"], "photo_urls": ["/media/…"],
  "vaccinations": [{ "occurred_on": "2026-03-13", "kind": "vaccine",
                     "title": "FMD first dose" }],
  "production_per_day": null, "production_kind": null,
  "offspring_count": 0, "expected_delivery_on": null,
  "for_sale": true, "asking_price": "168000.00",
  "seller": { "name": "Rahima Khatun", "district": "Mymensingh",
              "animals_on_record": 8, "keeping_records_since": "2026-01-18" },
  "public_url": "http://localhost:3000/a/CW-0142" }
```

That is the **complete** field set. There is no purchase price, no feed or
medicine cost, no margin, no phone number, and no id — `schemas/public.py` has
nowhere to put them, and `tests/test_api_public.py` asserts it stays that way.
Vaccination entries carry no cost; weight points carry nothing but the weight.

`404` for an unknown or archived tag.

### `GET /public/animals/{tag}/qr.png` → `image/png`

The image printed on the ear tag. Encodes the **web** URL
(`PUBLIC_BASE_URL/a/{tag}`), not this API — scanning opens a page, not JSON.
Cached a day.

---

## Meta

`GET /health` (outside `/api/v1`) → `{"status": "ok", "service": "khamar_tag",
"environment": "development"}`.
