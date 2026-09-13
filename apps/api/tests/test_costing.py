"""Rules 2, 4 and 5: cost per kg of gain, the 30-day P&L, and lifetime cost."""

from datetime import date
from decimal import Decimal

from app.services import costing
from app.services.costing import FeedCharge, MedCharge, ProductionRecord
from app.services.growth import WeightPoint

TODAY = date(2026, 9, 10)


def F(iso: str, cost) -> FeedCharge:  # noqa: N802
    return FeedCharge(date.fromisoformat(iso), Decimal(str(cost)))


def M(iso: str, cost) -> MedCharge:  # noqa: N802
    return MedCharge(date.fromisoformat(iso), Decimal(str(cost)))


def R(iso: str, qty, price) -> ProductionRecord:  # noqa: N802
    return ProductionRecord(date.fromisoformat(iso), Decimal(str(qty)), Decimal(str(price)))


def P(iso: str, kg) -> WeightPoint:  # noqa: N802
    return WeightPoint(date.fromisoformat(iso), Decimal(str(kg)))


# Lalu's three most recent feed days from the prototype.
LALU_FEED = [
    F("2026-09-09", 114),
    F("2026-09-09", 60),
    F("2026-09-09", 87),
    F("2026-09-08", 114),
    F("2026-09-08", 60),
    F("2026-09-07", 114),
    F("2026-09-07", 60),
]


# --- feed ---------------------------------------------------------------


def test_feed_cost_sums_the_window():
    assert costing.feed_cost(LALU_FEED, TODAY, 30) == Decimal("609.00")


def test_feed_cost_excludes_entries_outside_the_window():
    older = [*LALU_FEED, F("2026-06-01", 5000)]
    assert costing.feed_cost(older, TODAY, 30) == Decimal("609.00")


def test_feed_cost_excludes_a_future_dated_entry():
    future = [*LALU_FEED, F("2026-09-20", 999)]
    assert costing.feed_cost(future, TODAY, 30) == Decimal("609.00")


def test_feed_per_day_averages_over_logged_days_not_window_length():
    """Three logged days, 609 taka. A missed day must not halve the average."""
    assert costing.feed_cost_per_day(LALU_FEED, TODAY, 7) == Decimal("203.00")


def test_feed_per_day_is_zero_with_nothing_logged():
    assert costing.feed_cost_per_day([], TODAY) == Decimal("0")


# --- cost per kg of gain (rule 2) ---------------------------------------


def test_cost_per_kg_of_gain():
    points = [P("2026-08-06", 347), P("2026-09-04", 372)]
    feed = [F("2026-08-10", 3000), F("2026-09-01", 2500)]
    # 5500 taka for 25 kg.
    assert costing.cost_per_kg_gain(points, feed) == Decimal("220.00")


def test_cost_per_kg_of_gain_only_counts_feed_inside_the_weighed_period():
    points = [P("2026-08-06", 347), P("2026-09-04", 372)]
    feed = [F("2026-07-01", 9999), F("2026-08-10", 5500), F("2026-09-09", 9999)]
    assert costing.cost_per_kg_gain(points, feed) == Decimal("220.00")


def test_cost_per_kg_of_gain_is_none_when_the_animal_did_not_gain():
    """Rule 2: return None rather than dividing by zero."""
    flat = [P("2026-08-06", 300), P("2026-09-04", 300)]
    lost = [P("2026-08-06", 300), P("2026-09-04", 290)]
    feed = [F("2026-08-10", 5000)]
    assert costing.cost_per_kg_gain(flat, feed) is None
    assert costing.cost_per_kg_gain(lost, feed) is None


def test_cost_per_kg_of_gain_needs_two_weigh_ins():
    assert costing.cost_per_kg_gain([P("2026-09-04", 372)], LALU_FEED) is None


def test_cost_per_kg_of_gain_counts_every_bird_in_a_flock():
    """A weigh-in is one bird; the feed bill is for all sixty. Rule 6's other half."""
    per_bird = [P("2026-08-06", "1.68"), P("2026-09-04", "1.78")]
    feed = [F("2026-08-10", 12000)]
    # 0.1 kg a bird x 60 birds = 6 kg across the flock.
    assert costing.cost_per_kg_gain(per_bird, feed, head_count=60) == Decimal("2000.00")
    # Treating the flock as one animal is out by exactly the head count.
    assert costing.cost_per_kg_gain(per_bird, feed) == Decimal("120000.00")


def test_lifetime_cost_per_kg_live_counts_every_bird_in_a_flock():
    lifetime = costing.lifetime_cost(
        purchase_price=Decimal("9600"),
        purchase_date=date(2026, 3, 12),
        feed=[F("2026-08-01", 12000)],
        medicine=[],
        points=[P("2026-09-04", "1.78")],
        today=TODAY,
        head_count=60,
    )
    # 21600 over 106.8 kg of live birds, not over one 1.78 kg hen.
    assert lifetime.total == Decimal("21600.00")
    assert lifetime.cost_per_kg_live == Decimal("202.25")


def test_cost_per_kg_of_gain_is_none_with_no_feed_logged():
    points = [P("2026-08-06", 347), P("2026-09-04", 372)]
    assert costing.cost_per_kg_gain(points, []) is None


# --- production ---------------------------------------------------------


def test_production_income_uses_the_snapshotted_price():
    """Kali's week: 62 litres at 72 taka."""
    week = [
        R("2026-09-09", 8.5, 72),
        R("2026-09-08", 9, 72),
        R("2026-09-07", 8.5, 72),
        R("2026-09-06", 9.5, 72),
        R("2026-09-05", 9, 72),
        R("2026-09-04", 8.5, 72),
        R("2026-09-03", 9, 72),
    ]
    assert costing.production_income(week, TODAY, 30) == Decimal("4464.00")
    assert costing.production_per_day(week, TODAY, 7) == Decimal("8.857")


def test_a_price_change_does_not_rewrite_older_entries():
    mixed = [R("2026-09-09", 10, 80), R("2026-09-08", 10, 72)]
    assert costing.production_income(mixed, TODAY, 30) == Decimal("1520.00")


# --- 30-day P&L (rule 4) ------------------------------------------------


def test_a_milking_cow_should_be_positive():
    pnl = costing.animal_pnl(
        feed=[F("2026-09-09", 100)],
        medicine=[M("2026-09-01", 50)],
        production=[R("2026-09-09", 9, 72)],
        today=TODAY,
    )
    assert pnl.income == Decimal("648.00")
    assert pnl.net == Decimal("498.00")
    assert pnl.is_fattening is False


def test_a_fattening_animal_is_negative_and_labelled_as_such():
    """Rule 4: negative every month by design, so the UI must not call it a loss."""
    pnl = costing.animal_pnl(feed=LALU_FEED, medicine=[], production=[], today=TODAY)
    assert pnl.net == Decimal("-609.00")
    assert pnl.is_fattening is True


# --- lifetime cost and margin (rule 5) ----------------------------------


def test_lifetime_cost_adds_purchase_feed_and_medicine():
    lifetime = costing.lifetime_cost(
        purchase_price=Decimal("96000"),
        purchase_date=date(2026, 3, 1),
        feed=[F("2026-04-01", 5000), F("2026-08-01", 4000)],
        medicine=[M("2026-03-10", 450), M("2026-05-02", 180)],
        points=[P("2026-09-04", 372)],
        today=TODAY,
    )
    assert lifetime.total == Decimal("105630.00")
    assert lifetime.days_held == 193
    assert lifetime.cost_per_kg_live == Decimal("283.95")


def test_lifetime_cost_of_an_animal_born_on_the_farm_starts_at_zero():
    lifetime = costing.lifetime_cost(
        purchase_price=None,
        purchase_date=None,
        feed=[F("2026-08-01", 1200)],
        medicine=[],
        points=[P("2026-06-05", 14.8), P("2026-09-04", 22.9)],
        today=TODAY,
    )
    assert lifetime.purchase_price == Decimal("0")
    assert lifetime.total == Decimal("1200.00")
    # Held since the first weigh-in, there being no purchase date.
    assert lifetime.days_held == 97


def test_profit_at_asking_price():
    lifetime = costing.lifetime_cost(
        purchase_price=Decimal("96000"),
        purchase_date=date(2026, 3, 1),
        feed=[F("2026-04-01", 20000)],
        medicine=[M("2026-03-10", 630)],
        points=[P("2026-09-04", 372)],
        today=TODAY,
    )
    assert costing.profit_at_price(Decimal("168000"), lifetime) == Decimal("51370.00")


def test_profit_can_be_negative_and_is_reported_as_such():
    lifetime = costing.lifetime_cost(
        purchase_price=Decimal("96000"),
        purchase_date=date(2026, 3, 1),
        feed=[F("2026-04-01", 20000)],
        medicine=[],
        points=[P("2026-09-04", 372)],
        today=TODAY,
    )
    assert costing.profit_at_price(Decimal("100000"), lifetime) == Decimal("-16000.00")


def test_money_rounds_to_whole_paisa_not_a_float():
    assert costing.money(Decimal("203.005")) == Decimal("203.01")
    assert isinstance(costing.money(Decimal("1")), Decimal)
