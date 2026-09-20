"""Rule 3 and rule 6: delivery dates, the state machine, and lay rate.

Gestation days used to come from a species enum + dict; they now come
straight off the species row (see app/core/constants.py SPECIES_SEED), so
these tests pass gestation_days directly (None for poultry) instead of a
Species member.
"""

from datetime import date
from decimal import Decimal

import pytest

from app.core.constants import BreedingState, Sex
from app.services import breeding

TODAY = date(2026, 9, 10)

COW_GESTATION = 283
GOAT_GESTATION = 150
POULTRY_GESTATION = None  # hens never gestate


# --- expected delivery (rule 3) -----------------------------------------


def test_cow_gestation_is_283_days():
    """Shanti, mated 18 April, is due 26 January."""
    assert breeding.expected_delivery(COW_GESTATION, date(2026, 4, 18)) == date(2027, 1, 26)


def test_goat_gestation_is_150_days():
    """Rani, mated 5 June, is due 2 November."""
    assert breeding.expected_delivery(GOAT_GESTATION, date(2026, 6, 5)) == date(2026, 11, 2)


def test_poultry_has_no_delivery_date():
    assert breeding.expected_delivery(POULTRY_GESTATION, date(2026, 6, 5)) is None


def test_no_mating_date_means_no_delivery_date():
    assert breeding.expected_delivery(COW_GESTATION, None) is None


def test_days_to_delivery_counts_down_and_then_goes_negative():
    assert breeding.days_to_delivery(GOAT_GESTATION, date(2026, 6, 5), TODAY) == 53
    assert breeding.days_to_delivery(GOAT_GESTATION, date(2026, 1, 1), TODAY) == -102


# --- the 45-day alert ---------------------------------------------------


@pytest.mark.parametrize(
    ("mated_on", "expected"),
    [
        (date(2026, 6, 5), False),  # due 2 Nov, 53 days out — outside the window
        (date(2026, 5, 28), True),  # due 25 Oct, 45 days out — exactly on the edge
        (date(2026, 5, 10), True),  # due 7 Oct, 27 days out
        (date(2026, 1, 1), True),  # due 31 May, already overdue and still worth showing
    ],
)
def test_delivery_alert_fires_inside_45_days(mated_on, expected):
    assert (
        breeding.is_delivery_alert(GOAT_GESTATION, BreedingState.PREGNANT, mated_on, TODAY)
        is expected
    )


def test_no_delivery_alert_for_an_animal_that_is_not_pregnant():
    assert (
        breeding.is_delivery_alert(COW_GESTATION, BreedingState.LACTATING, date(2026, 7, 1), TODAY)
        is False
    )


def test_no_delivery_alert_for_poultry():
    assert (
        breeding.is_delivery_alert(
            POULTRY_GESTATION, BreedingState.PREGNANT, date(2026, 7, 1), TODAY
        )
        is False
    )


# --- the state machine --------------------------------------------------


def test_a_new_female_cow_starts_dry_and_a_flock_starts_laying():
    assert breeding.default_state(COW_GESTATION, Sex.FEMALE) is BreedingState.DRY
    assert breeding.default_state(POULTRY_GESTATION, Sex.FEMALE) is BreedingState.LAYING


def test_males_have_no_breeding_state():
    assert breeding.default_state(COW_GESTATION, Sex.MALE) is None


def test_recording_a_mating_makes_her_pregnant():
    assert (
        breeding.next_state(
            gestation_days=COW_GESTATION, current=BreedingState.DRY, mated_on=date(2026, 4, 18)
        )
        is BreedingState.PREGNANT
    )


def test_delivering_moves_her_into_milk():
    assert (
        breeding.next_state(
            gestation_days=COW_GESTATION,
            current=BreedingState.PREGNANT,
            delivered_on=date(2026, 4, 2),
        )
        is BreedingState.LACTATING
    )


def test_a_cow_in_milk_can_be_mated_again():
    """Kali's case: delivered in April, mated again in June, still milking."""
    assert (
        breeding.next_state(
            gestation_days=COW_GESTATION,
            current=BreedingState.LACTATING,
            mated_on=date(2026, 6, 22),
        )
        is BreedingState.PREGNANT
    )


def test_delivery_wins_over_a_mating_date_in_the_same_update():
    assert (
        breeding.next_state(
            gestation_days=COW_GESTATION,
            current=BreedingState.PREGNANT,
            mated_on=date(2026, 6, 22),
            delivered_on=date(2026, 9, 1),
        )
        is BreedingState.LACTATING
    )


def test_nothing_moves_a_flock_off_laying():
    for state in BreedingState:
        assert (
            breeding.next_state(
                gestation_days=POULTRY_GESTATION, current=state, mated_on=date(2026, 6, 5)
            )
            is BreedingState.LAYING
        )


def test_an_update_with_no_dates_leaves_the_state_alone():
    assert (
        breeding.next_state(gestation_days=GOAT_GESTATION, current=BreedingState.DRY)
        is BreedingState.DRY
    )


# --- status roll-up -----------------------------------------------------


def test_status_carries_the_derived_dates():
    st = breeding.status(
        gestation_days=GOAT_GESTATION,
        state=BreedingState.PREGNANT,
        mated_on=date(2026, 6, 5),
        delivered_on=None,
        offspring_count=1,
        today=TODAY,
    )
    assert st.expected_delivery_on == date(2026, 11, 2)
    assert st.days_to_delivery == 53
    assert st.delivery_alert is False
    assert st.offspring_count == 1


# --- lay rate (rule 6) --------------------------------------------------


def test_lay_rate_is_eggs_per_bird_per_day():
    """The prototype's flock: 44 eggs from 60 birds."""
    assert breeding.lay_rate(Decimal("44"), 60) == Decimal("73.3")


def test_lay_rate_of_an_empty_flock_is_none():
    assert breeding.lay_rate(Decimal("44"), 0) is None
