from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..clock import utcnow
from ..config import settings
from ..errors import Conflict, NotFound
from ..models import (
    Floor,
    ParkingLot,
    ParkingSession,
    Reservation,
    ReservationStatus,
    Spot,
    Vehicle,
)
from .availability import best_fit, expire_no_shows, free_spots
from .pricing import compute_fee


def find_vehicle(db: Session, plate: str) -> Vehicle:
    vehicle = db.scalar(select(Vehicle).where(Vehicle.plate == plate))
    if vehicle is None:
        raise NotFound(f"Plate {plate} is not registered")
    return vehicle


def open_session_for(db: Session, vehicle_id: int) -> ParkingSession | None:
    return db.scalar(
        select(ParkingSession).where(
            ParkingSession.vehicle_id == vehicle_id, ParkingSession.check_out_at.is_(None)
        )
    )


def spot_is_occupied(db: Session, spot_id: int) -> bool:
    return (
        db.scalar(
            select(ParkingSession.id).where(
                ParkingSession.spot_id == spot_id, ParkingSession.check_out_at.is_(None)
            )
        )
        is not None
    )


def check_in(db: Session, plate: str, lot_id: int, now: datetime | None = None) -> tuple[ParkingSession, str]:
    """Check a vehicle in at a lot's gate. Returns the session and a human-readable message."""
    now = now or utcnow()
    lot = db.get(ParkingLot, lot_id)
    if lot is None:
        raise NotFound("Parking lot not found")

    expire_no_shows(db, now)
    vehicle = find_vehicle(db, plate)
    if open_session_for(db, vehicle.id) is not None:
        raise Conflict(f"{plate} is already checked in")

    early = timedelta(minutes=settings.EARLY_CHECKIN_MINUTES)
    reservation = _matching_reservation(db, vehicle.id, lot.id, now, early)

    if reservation is not None:
        spot = reservation.spot
        message = f"Reservation #{reservation.id}: park in {spot.code}"
        if spot_is_occupied(db, spot.id) or not spot.is_active:
            # Previous driver overstayed (or spot taken out of service): move to another spot.
            candidates = [
                s
                for s in free_spots(db, lot.id, now, reservation.end_at, vehicle.vehicle_type, now=now)
                if s.id != spot.id
            ]
            new_spot = best_fit(candidates, want_charger=vehicle.is_ev)
            if new_spot is None:
                raise Conflict(f"Reserved spot {spot.code} is still occupied and no other spot is free")
            message = f"Reserved spot {spot.code} is occupied; moved to {new_spot.code}"
            reservation.spot_id = new_spot.id
            spot = new_spot
        reservation.status = ReservationStatus.CHECKED_IN
        expected_end = reservation.end_at
    else:
        expected_end = now + timedelta(hours=settings.WALK_IN_HOURS)
        candidates = free_spots(db, lot.id, now, expected_end, vehicle.vehicle_type, now=now)
        spot = best_fit(candidates, want_charger=vehicle.is_ev)
        if spot is None:
            raise Conflict(f"No free spot for a walk-in {vehicle.vehicle_type.value.lower()} right now")
        message = f"Walk-in: park in {spot.code}"

    session = ParkingSession(
        spot_id=spot.id,
        vehicle_id=vehicle.id,
        reservation_id=reservation.id if reservation else None,
        check_in_at=now,
        expected_end_at=expected_end,
        hourly_rate_cents=lot.hourly_rate(spot.size),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session, message


def _matching_reservation(
    db: Session, vehicle_id: int, lot_id: int, now: datetime, early: timedelta
) -> Reservation | None:
    """The vehicle's confirmed reservation at this lot whose window covers now (allowing early arrival)."""
    return db.scalar(
        select(Reservation)
        .join(Spot)
        .join(Floor)
        .where(
            Reservation.vehicle_id == vehicle_id,
            Reservation.status == ReservationStatus.CONFIRMED,
            Floor.lot_id == lot_id,
            Reservation.start_at <= now + early,
            Reservation.end_at > now,
        )
        .order_by(Reservation.start_at)
        .limit(1)
    )


def running_fee(session: ParkingSession, now: datetime | None = None) -> int:
    now = now or utcnow()
    end = session.check_out_at or now
    reserved_end = session.reservation.end_at if session.reservation else None
    return compute_fee(session.check_in_at, end, session.hourly_rate_cents, reserved_end)


def check_out(db: Session, plate: str, now: datetime | None = None) -> ParkingSession:
    now = now or utcnow()
    vehicle = find_vehicle(db, plate)
    session = open_session_for(db, vehicle.id)
    if session is None:
        raise Conflict(f"{plate} is not checked in")
    session.check_out_at = now
    session.fee_cents = running_fee(session, now)
    if session.reservation is not None:
        session.reservation.status = ReservationStatus.COMPLETED
    db.commit()
    db.refresh(session)
    return session
