from datetime import datetime, timedelta

from app.services.availability import overlaps
from app.services.pricing import compute_fee

T0 = datetime(2026, 1, 1, 9, 0)


def test_free_minutes():
    assert compute_fee(T0, T0 + timedelta(minutes=10), 300) == 0


def test_rounds_up_to_whole_hours():
    assert compute_fee(T0, T0 + timedelta(minutes=11), 300) == 300
    assert compute_fee(T0, T0 + timedelta(minutes=60), 300) == 300
    assert compute_fee(T0, T0 + timedelta(minutes=61), 300) == 600


def test_overstay_charged_at_multiplier():
    # Reserved 2h, stayed 2h30 -> 2h regular + 1h overstay at 1.5x
    fee = compute_fee(T0, T0 + timedelta(hours=2, minutes=30), 200, reserved_end=T0 + timedelta(hours=2))
    assert fee == 2 * 200 + 300


def test_leaving_early_pays_only_time_parked():
    fee = compute_fee(T0, T0 + timedelta(minutes=50), 200, reserved_end=T0 + timedelta(hours=3))
    assert fee == 200


def test_back_to_back_windows_do_not_overlap():
    a = (T0, T0 + timedelta(hours=1))
    b = (T0 + timedelta(hours=1), T0 + timedelta(hours=2))
    assert not overlaps(*a, *b)
    assert overlaps(*a, T0 + timedelta(minutes=59), T0 + timedelta(hours=2))
