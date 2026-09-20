"""Rule 1: ADG, and the species floor that flags a stalling animal.

Gain bands used to come from a species enum + dict; they now come straight
off the species row (see app/core/constants.py SPECIES_SEED), so these tests
pass the (low, high) band directly instead of a Species member.
"""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.services import growth
from app.services.growth import WeightPoint

TODAY = date(2026, 9, 10)

# (low, high) kg/day, matching SPECIES_SEED in app/core/constants.py.
COW_BAND = (Decimal("0.45"), Decimal("0.75"))
GOAT_BAND = (Decimal("0.08"), Decimal("0.14"))
HEN_BAND = (Decimal("0.012"), Decimal("0.022"))


def P(iso: str, kg) -> WeightPoint:  # noqa: N802
    return WeightPoint(date.fromisoformat(iso), Decimal(str(kg)))


# Lalu's last two weigh-ins from the prototype: 347 kg to 372 kg over 29 days.
LALU = [P("2026-08-06", 347), P("2026-09-04", 372)]


def test_adg_is_the_gap_between_the_last_two_weigh_ins():
    assert growth.average_daily_gain(LALU) == Decimal("0.8621")


def test_adg_ignores_earlier_points():
    with_history = [P("2026-04-04", 238), P("2026-07-05", 318), *LALU]
    assert growth.average_daily_gain(with_history) == growth.average_daily_gain(LALU)


def test_adg_needs_two_weigh_ins():
    assert growth.average_daily_gain([]) is None
    assert growth.average_daily_gain([P("2026-09-04", 372)]) is None


def test_adg_is_none_when_two_weigh_ins_share_a_day():
    """No elapsed time, no rate — better than dividing by zero."""
    same_day = [P("2026-09-04", 370), P("2026-09-04", 372)]
    assert growth.average_daily_gain(same_day) is None


def test_points_do_not_have_to_arrive_in_order():
    assert growth.average_daily_gain(list(reversed(LALU))) == Decimal("0.8621")


@pytest.mark.parametrize(
    ("low", "adg", "flagged"),
    [
        (COW_BAND[0], Decimal("0.86"), False),
        (COW_BAND[0], Decimal("0.45"), False),  # exactly the floor is still normal
        (COW_BAND[0], Decimal("0.30"), True),
        (GOAT_BAND[0], Decimal("0.09"), False),
        (GOAT_BAND[0], Decimal("0.05"), True),
        (HEN_BAND[0], Decimal("0.015"), False),
        (HEN_BAND[0], Decimal("0.005"), True),
    ],
)
def test_below_normal_uses_the_species_floor(low, adg, flagged):
    assert growth.is_below_normal(low, adg) is flagged


def test_an_unknown_rate_is_not_a_flag():
    assert growth.is_below_normal(COW_BAND[0], None) is False


def test_kali_is_flagged_as_gaining_too_slowly():
    """The prototype's milking cow gains 2 kg in 29 days. That is the alert."""
    kali = [P("2026-08-06", 297), P("2026-09-04", 299)]
    summary = growth.summarise(*COW_BAND, kali, TODAY)
    assert summary.below_normal is True
    assert summary.adg == Decimal("0.0690")


def test_total_gain_spans_the_whole_record():
    points = [P("2026-04-04", 238), *LALU]
    assert growth.total_gain(points) == Decimal("134")
    assert growth.weighed_span_days(points) == 153


def test_weigh_in_alert_fires_after_35_days():
    recent = [P((TODAY - timedelta(days=35)).isoformat(), 300)]
    stale = [P((TODAY - timedelta(days=36)).isoformat(), 300)]
    assert growth.needs_weighing(recent, TODAY) is False
    assert growth.needs_weighing(stale, TODAY) is True


def test_an_animal_never_weighed_needs_weighing():
    assert growth.needs_weighing([], TODAY) is True


def test_band_projection_brackets_a_normal_animal():
    """The shaded band on the chart: where a normal cow would be by now."""
    low, high = growth.band_projection(*COW_BAND, LALU, date(2026, 9, 5))
    # 30 days from the first point at 347 kg.
    assert low == Decimal("360.50")
    assert high == Decimal("369.50")


def test_summary_of_an_animal_with_no_weigh_ins():
    summary = growth.summarise(*GOAT_BAND, [], TODAY)
    assert summary.latest_kg is None
    assert summary.adg is None
    assert summary.below_normal is False
    assert summary.needs_weighing is True
    assert summary.total_gain_kg == Decimal("0")
