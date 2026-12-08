from collections import Counter, defaultdict
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..clock import utcnow
from ..models import HOLDING_STATUSES, ParkingLot, ParkingSession, Reservation, ReservationStatus
from ..schemas import FloorOut, FloorStatusOut, LotOut, LotStatusOut, SpotStatusOut
from .availability import expire_no_shows, lot_spots

STATUSES = ("AVAILABLE", "BOOKED", "OCCUPIED", "INACTIVE")


def lot_status(db: Session, lot: ParkingLot, window_minutes: int = 60, now: datetime | None = None) -> LotStatusOut:
    """Live status of every spot in a lot.

    OCCUPIED: a vehicle is parked there now.
    BOOKED:   a confirmed reservation overlaps [now, now + window_minutes).
    AVAILABLE: otherwise (next_reservation_at shows any later booking).
    """
    now = now or utcnow()
    expire_no_shows(db, now)
    db.commit()

    window_end = now + timedelta(minutes=window_minutes)
    spots = lot_spots(db, lot.id)
    spot_ids = [s.id for s in spots]

    sessions = {
        s.spot_id: s
        for s in db.scalars(
            select(ParkingSession)
            .options(joinedload(ParkingSession.vehicle))
            .where(ParkingSession.spot_id.in_(spot_ids), ParkingSession.check_out_at.is_(None))
        )
    }
    upcoming: dict[int, list[Reservation]] = defaultdict(list)
    for r in db.scalars(
        select(Reservation)
        .options(joinedload(Reservation.vehicle))
        .where(
            Reservation.spot_id.in_(spot_ids),
            Reservation.status.in_(HOLDING_STATUSES),
            Reservation.end_at > now,
        )
        .order_by(Reservation.start_at)
    ):
        upcoming[r.spot_id].append(r)

    floors: dict[int, FloorStatusOut] = {}
    totals: Counter[str] = Counter({k: 0 for k in STATUSES})
    for spot in spots:
        confirmed = [r for r in upcoming[spot.id] if r.status == ReservationStatus.CONFIRMED]
        out = SpotStatusOut(
            id=spot.id,
            code=spot.code,
            size=spot.size,
            has_charger=spot.has_charger,
            is_active=spot.is_active,
            status="AVAILABLE",
        )
        session = sessions.get(spot.id)
        current = next((r for r in confirmed if r.start_at < window_end), None)
        if session is not None:
            out.status = "OCCUPIED"
            out.plate = session.vehicle.plate
            out.since = session.check_in_at
            out.until = session.expected_end_at
            out.session_id = session.id
            out.reservation_id = session.reservation_id
        elif not spot.is_active:
            out.status = "INACTIVE"
        elif current is not None:
            out.status = "BOOKED"
            out.plate = current.vehicle.plate
            out.since = current.start_at
            out.until = current.end_at
            out.reservation_id = current.id
        later = [r for r in confirmed if r is not current and r.start_at >= now]
        if later:
            out.next_reservation_at = later[0].start_at

        floor = spot.floor
        if floor.id not in floors:
            floors[floor.id] = FloorStatusOut(
                floor=FloorOut.model_validate(floor), counts={k: 0 for k in STATUSES}, spots=[]
            )
        floors[floor.id].spots.append(out)
        floors[floor.id].counts[out.status] += 1
        totals[out.status] += 1

    totals["TOTAL"] = len(spots)
    for f in floors.values():
        f.counts["TOTAL"] = len(f.spots)
    return LotStatusOut(
        lot=LotOut.model_validate(lot),
        as_of=now,
        booked_window_minutes=window_minutes,
        counts=dict(totals),
        floors=list(floors.values()),
    )
