from collections.abc import Iterable
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from ..clock import utcnow
from ..config import settings
from ..models import (
    COMPATIBLE_SIZES,
    HOLDING_STATUSES,
    Floor,
    ParkingSession,
    Reservation,
    ReservationStatus,
    Spot,
    SpotSize,
    VehicleType,
)

SIZE_RANK = {SpotSize.SMALL: 0, SpotSize.MEDIUM: 1, SpotSize.LARGE: 2}


def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    """Half-open windows [start, end): back-to-back windows do not overlap."""
    return a_start < b_end and b_start < a_end


def expire_no_shows(db: Session, now: datetime | None = None) -> int:
    """Mark CONFIRMED reservations as EXPIRED once the grace period after start has passed."""
    now = now or utcnow()
    cutoff = now - timedelta(minutes=settings.GRACE_MINUTES)
    result = db.execute(
        update(Reservation)
        .where(Reservation.status == ReservationStatus.CONFIRMED, Reservation.start_at <= cutoff)
        .values(status=ReservationStatus.EXPIRED)
        .execution_options(synchronize_session="fetch")
    )
    return result.rowcount or 0


def lot_spots(db: Session, lot_id: int) -> list[Spot]:
    return list(
        db.scalars(
            select(Spot)
            .join(Floor)
            .where(Floor.lot_id == lot_id)
            .options(joinedload(Spot.floor))
            .order_by(Floor.level, Spot.code)
        )
    )


def busy_spot_ids(
    db: Session,
    spot_ids: Iterable[int],
    start: datetime,
    end: datetime,
    now: datetime | None = None,
) -> set[int]:
    """Spots that cannot be used during [start, end).

    A spot is busy if a holding reservation overlaps the window, or a vehicle is
    parked there and is not expected to leave before the window starts. An
    overstaying vehicle (past its expected end) is treated as staying until now.
    """
    now = now or utcnow()
    ids = list(spot_ids)
    if not ids:
        return set()

    busy = set(
        db.scalars(
            select(Reservation.spot_id).where(
                Reservation.spot_id.in_(ids),
                Reservation.status.in_(HOLDING_STATUSES),
                Reservation.start_at < end,
                Reservation.end_at > start,
            )
        )
    )
    open_sessions = db.scalars(
        select(ParkingSession).where(
            ParkingSession.spot_id.in_(ids),
            ParkingSession.check_out_at.is_(None),
            ParkingSession.check_in_at < end,
        )
    )
    for s in open_sessions:
        if max(s.expected_end_at, now) > start:
            busy.add(s.spot_id)
    return busy


def free_spots(
    db: Session,
    lot_id: int,
    start: datetime,
    end: datetime,
    vehicle_type: VehicleType | None = None,
    ev_only: bool = False,
    now: datetime | None = None,
) -> list[Spot]:
    spots = [s for s in lot_spots(db, lot_id) if s.is_active]
    if vehicle_type is not None:
        allowed = COMPATIBLE_SIZES[vehicle_type]
        spots = [s for s in spots if s.size in allowed]
    if ev_only:
        spots = [s for s in spots if s.has_charger]
    busy = busy_spot_ids(db, (s.id for s in spots), start, end, now)
    return [s for s in spots if s.id not in busy]


def best_fit(spots: list[Spot], want_charger: bool = False) -> Spot | None:
    """Pick the smallest suitable spot; keep chargers for EVs; lower floors first."""
    if not spots:
        return None
    return min(
        spots,
        key=lambda s: (
            SIZE_RANK[s.size],
            s.has_charger != want_charger,
            s.floor.level,
            s.code,
        ),
    )
