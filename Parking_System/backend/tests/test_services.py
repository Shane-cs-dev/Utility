"""Service-level tests that need to control the clock."""
from datetime import timedelta

import pytest
from fastapi import HTTPException

from app.clock import utcnow
from app.models import ReservationStatus, VehicleType
from app.services.availability import expire_no_shows, free_spots
from app.services.reservations import create_reservation
from app.services.sessions import check_in, check_out

from .conftest import make_user


def test_no_show_expires_after_grace_and_frees_spot(db, lot):
    truck = make_user(db, "TRK1", VehicleType.LARGE)
    now = utcnow().replace(microsecond=0)
    start = now + timedelta(minutes=30)
    r = create_reservation(db, truck, lot.id, truck.vehicles[0].id, start, start + timedelta(hours=2), now=now)
    assert free_spots(db, lot.id, start, start + timedelta(hours=1), VehicleType.LARGE, now=now) == []

    later = start + timedelta(minutes=14)
    expire_no_shows(db, later)
    db.commit()
    db.refresh(r)
    assert r.status == ReservationStatus.CONFIRMED

    later = start + timedelta(minutes=15)
    assert expire_no_shows(db, later) == 1
    db.commit()
    db.refresh(r)
    assert r.status == ReservationStatus.EXPIRED
    assert len(free_spots(db, lot.id, later, later + timedelta(hours=1), VehicleType.LARGE, now=later)) == 1


def test_overstay_fee_and_reassignment(db, lot):
    """Driver A overstays; driver B arrives for the same spot and is moved elsewhere."""
    a = make_user(db, "AAA1")
    b = make_user(db, "BBB1")
    now = utcnow().replace(microsecond=0)
    m1 = next(s for s in lot.floors[0].spots if s.code == "M-001")

    ra = create_reservation(db, a, lot.id, a.vehicles[0].id, now, now + timedelta(hours=1), spot_id=m1.id, now=now)
    rb = create_reservation(
        db, b, lot.id, b.vehicles[0].id, now + timedelta(hours=1), now + timedelta(hours=2), spot_id=m1.id, now=now
    )
    check_in(db, "AAA1", lot.id, now=now)

    # B arrives on time; A is still parked in M-001.
    t = now + timedelta(hours=1)
    session_b, message = check_in(db, "BBB1", lot.id, now=t)
    assert session_b.spot.code != "M-001" and "moved" in message
    db.refresh(rb)
    assert rb.status == ReservationStatus.CHECKED_IN and rb.spot_id == session_b.spot_id

    # A leaves 1h20m late: 1h regular + 2h overstay (rounded up) at 1.5x (medium = 200c/h)
    session_a = check_out(db, "AAA1", now=now + timedelta(hours=2, minutes=20))
    assert session_a.fee_cents == 200 + 2 * 300
    db.refresh(ra)
    assert ra.status == ReservationStatus.COMPLETED


def test_walk_in_blocked_when_upcoming_reservation_holds_only_spot(db, lot):
    truck = make_user(db, "TRK1", VehicleType.LARGE)
    walk = make_user(db, "TRK2", VehicleType.LARGE)
    now = utcnow().replace(microsecond=0)
    create_reservation(
        db, truck, lot.id, truck.vehicles[0].id, now + timedelta(hours=1), now + timedelta(hours=3), now=now
    )
    with pytest.raises(HTTPException) as exc:
        check_in(db, "TRK2", lot.id, now=now)  # walk-ins need the spot for 2h
    assert exc.value.status_code == 409


def test_late_arrival_after_grace_becomes_walk_in(db, lot):
    driver = make_user(db, "DRV1")
    now = utcnow().replace(microsecond=0)
    r = create_reservation(db, driver, lot.id, driver.vehicles[0].id, now, now + timedelta(hours=2), now=now)
    session, message = check_in(db, "DRV1", lot.id, now=now + timedelta(minutes=20))
    db.refresh(r)
    assert r.status == ReservationStatus.EXPIRED
    assert session.reservation_id is None and message.startswith("Walk-in")
