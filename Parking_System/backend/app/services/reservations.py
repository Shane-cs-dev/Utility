from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..clock import utcnow
from ..config import settings
from ..errors import BadRequest, Conflict, NotFound
from ..models import (
    COMPATIBLE_SIZES,
    HOLDING_STATUSES,
    Floor,
    ParkingLot,
    Reservation,
    ReservationStatus,
    Spot,
    User,
    Vehicle,
)
from .availability import best_fit, expire_no_shows, free_spots

MIN_DURATION = timedelta(minutes=15)
CLOCK_SKEW = timedelta(minutes=2)  # tolerate slightly-behind phone clocks


def check_lot_hours(lot: ParkingLot, start: datetime, end: datetime) -> None:
    if lot.open_time is None or lot.close_time is None:
        return
    tz = ZoneInfo(lot.timezone)
    utc = ZoneInfo("UTC")
    local_start = start.replace(tzinfo=utc).astimezone(tz)
    local_end = end.replace(tzinfo=utc).astimezone(tz)
    if (
        local_start.date() != local_end.date()
        or local_start.time() < lot.open_time
        or local_end.time() > lot.close_time
    ):
        raise BadRequest(
            f"{lot.name} is open {lot.open_time:%H:%M}-{lot.close_time:%H:%M} ({lot.timezone}); "
            "the reservation must fit within one day's opening hours"
        )


def validate_window(start: datetime, end: datetime, now: datetime) -> None:
    if end <= start:
        raise BadRequest("End time must be after start time")
    if start < now - CLOCK_SKEW:
        raise BadRequest("Start time is in the past")
    if end - start < MIN_DURATION:
        raise BadRequest("Reservations must be at least 15 minutes")
    if end - start > timedelta(hours=settings.MAX_RESERVATION_HOURS):
        raise BadRequest(f"Reservations can be at most {settings.MAX_RESERVATION_HOURS} hours")


def create_reservation(
    db: Session,
    user: User,
    lot_id: int,
    vehicle_id: int,
    start: datetime,
    end: datetime,
    spot_id: int | None = None,
    ev_only: bool = False,
    now: datetime | None = None,
) -> Reservation:
    now = now or utcnow()
    validate_window(start, end, now)

    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None or vehicle.user_id != user.id:
        raise NotFound("Vehicle not found")
    lot = db.get(ParkingLot, lot_id)
    if lot is None:
        raise NotFound("Parking lot not found")
    check_lot_hours(lot, start, end)

    # Everything below runs in one transaction; on SQLite it holds the write lock
    # (BEGIN IMMEDIATE), so a concurrent booking cannot slip in between the
    # availability check and the insert.
    expire_no_shows(db, now)

    clash = db.scalar(
        select(Reservation).where(
            Reservation.vehicle_id == vehicle.id,
            Reservation.status.in_(HOLDING_STATUSES),
            Reservation.start_at < end,
            Reservation.end_at > start,
        )
    )
    if clash is not None:
        raise Conflict(f"{vehicle.plate} already has a reservation overlapping that time (#{clash.id})")

    candidates = free_spots(db, lot.id, start, end, vehicle.vehicle_type, ev_only, now)

    if spot_id is not None:
        spot = db.get(Spot, spot_id)
        if spot is None or db.get(Floor, spot.floor_id).lot_id != lot.id:
            raise NotFound("Spot not found in this lot")
        if spot.size not in COMPATIBLE_SIZES[vehicle.vehicle_type]:
            raise BadRequest(f"Spot {spot.code} ({spot.size.value}) does not fit a {vehicle.vehicle_type.value}")
        if not spot.is_active:
            raise BadRequest(f"Spot {spot.code} is not in service")
        if all(c.id != spot.id for c in candidates):
            raise Conflict(f"Spot {spot.code} is already booked for that time")
    else:
        spot = best_fit(candidates, want_charger=ev_only or vehicle.is_ev)
        if spot is None:
            raise Conflict("No free spots for that vehicle and time")

    reservation = Reservation(
        user_id=user.id,
        vehicle_id=vehicle.id,
        spot_id=spot.id,
        start_at=start,
        end_at=end,
        status=ReservationStatus.CONFIRMED,
        created_at=now,
    )
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return reservation


def cancel_reservation(db: Session, user: User, reservation_id: int, now: datetime | None = None) -> Reservation:
    now = now or utcnow()
    reservation = db.get(Reservation, reservation_id)
    if reservation is None or reservation.user_id != user.id:
        raise NotFound("Reservation not found")
    if reservation.status != ReservationStatus.CONFIRMED:
        raise Conflict(f"Only confirmed reservations can be cancelled (this one is {reservation.status.value})")
    if now >= reservation.start_at:
        raise Conflict("Reservations can only be cancelled before they start")
    reservation.status = ReservationStatus.CANCELLED
    db.commit()
    return reservation
