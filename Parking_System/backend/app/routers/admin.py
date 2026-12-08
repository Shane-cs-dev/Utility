from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..clock import utcnow
from ..db import get_db
from ..errors import BadRequest, Conflict, NotFound
from ..models import Floor, ParkingLot, ParkingSession, Reservation, ReservationStatus, Spot, User
from ..schemas import (
    AdminReservationOut,
    AdminSessionOut,
    CheckInIn,
    FloorIn,
    FloorOut,
    GateResult,
    LotIn,
    LotOut,
    LotStatusOut,
    PlateIn,
    SpotOut,
    SpotPatch,
    SpotsBulkIn,
)
from ..security import require_admin
from ..serializers import admin_reservation_out, admin_session_out, session_out
from ..services.availability import expire_no_shows
from ..services.sessions import check_in, check_out
from ..services.status import lot_status

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _lot(db: Session, lot_id: int) -> ParkingLot:
    lot = db.get(ParkingLot, lot_id)
    if lot is None:
        raise NotFound("Parking lot not found")
    return lot


# ---------- setup ----------

@router.get("/lots", response_model=list[LotOut])
def list_lots(db: Session = Depends(get_db)):
    return list(db.scalars(select(ParkingLot).order_by(ParkingLot.name)))


@router.post("/lots", response_model=LotOut, status_code=201)
def create_lot(data: LotIn, db: Session = Depends(get_db)):
    try:
        ZoneInfo(data.timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise BadRequest(f"Unknown timezone {data.timezone!r}")
    if (data.open_time is None) != (data.close_time is None):
        raise BadRequest("Set both open_time and close_time, or neither for 24h")
    if data.open_time is not None and data.close_time <= data.open_time:
        raise BadRequest("close_time must be after open_time (overnight hours: leave both empty)")
    lot = ParkingLot(**data.model_dump())
    db.add(lot)
    db.commit()
    db.refresh(lot)
    return lot


@router.post("/lots/{lot_id}/floors", response_model=FloorOut, status_code=201)
def create_floor(lot_id: int, data: FloorIn, db: Session = Depends(get_db)):
    lot = _lot(db, lot_id)
    if db.scalar(select(Floor).where(Floor.lot_id == lot.id, Floor.level == data.level)):
        raise Conflict(f"Level {data.level} already exists in {lot.name}")
    floor = Floor(lot_id=lot.id, level=data.level, name=data.name)
    db.add(floor)
    db.commit()
    db.refresh(floor)
    return floor


@router.post("/floors/{floor_id}/spots", response_model=list[SpotOut], status_code=201)
def create_spots(floor_id: int, data: SpotsBulkIn, db: Session = Depends(get_db)):
    floor = db.get(Floor, floor_id)
    if floor is None:
        raise NotFound("Floor not found")
    prefix = (data.prefix or floor.name).strip()
    existing = {s.code for s in floor.spots}
    spots, n = [], 1
    while len(spots) < data.count:
        code = f"{prefix}-{n:03d}"
        n += 1
        if code in existing:
            continue
        spots.append(Spot(floor_id=floor.id, code=code, size=data.size, has_charger=data.has_charger))
    db.add_all(spots)
    db.commit()
    return spots


@router.patch("/spots/{spot_id}", response_model=SpotOut)
def update_spot(spot_id: int, data: SpotPatch, db: Session = Depends(get_db)):
    spot = db.get(Spot, spot_id)
    if spot is None:
        raise NotFound("Spot not found")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(spot, field, value)
    db.commit()
    return spot


# ---------- tracking ----------

@router.get("/lots/{lot_id}/status", response_model=LotStatusOut)
def status(lot_id: int, window_minutes: int = Query(60, ge=0, le=24 * 60), db: Session = Depends(get_db)):
    return lot_status(db, _lot(db, lot_id), window_minutes)


@router.get("/reservations", response_model=list[AdminReservationOut])
def reservations(
    lot_id: int | None = None,
    status: ReservationStatus | None = None,
    day: date | None = Query(None, description="Lot-local date (YYYY-MM-DD); requires lot_id"),
    db: Session = Depends(get_db),
):
    now = utcnow()
    expire_no_shows(db, now)
    db.commit()
    q = select(Reservation).join(Spot).join(Floor).order_by(Reservation.start_at)
    if lot_id is not None:
        q = q.where(Floor.lot_id == lot_id)
    if status is not None:
        q = q.where(Reservation.status == status)
    if day is not None:
        if lot_id is None:
            raise BadRequest("day filter requires lot_id")
        tz = ZoneInfo(_lot(db, lot_id).timezone)
        start = datetime.combine(day, time.min, tz).astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
        end = start + timedelta(days=1)
        q = q.where(Reservation.start_at < end, Reservation.end_at > start)
    return [admin_reservation_out(r, now) for r in db.scalars(q)]


@router.get("/sessions", response_model=list[AdminSessionOut])
def sessions(lot_id: int | None = None, active: bool = True, db: Session = Depends(get_db)):
    q = select(ParkingSession).join(Spot).join(Floor).order_by(ParkingSession.check_in_at.desc())
    if lot_id is not None:
        q = q.where(Floor.lot_id == lot_id)
    q = q.where(ParkingSession.check_out_at.is_(None) if active else ParkingSession.check_out_at.is_not(None))
    now = utcnow()
    return [admin_session_out(s, now) for s in db.scalars(q.limit(500))]


# ---------- gate ----------

def _gate_result(session: ParkingSession, message: str) -> GateResult:
    floor = session.spot.floor
    return GateResult(
        plate=session.vehicle.plate,
        spot_code=session.spot.code,
        floor_name=floor.name,
        lot_name=floor.lot.name,
        reservation_id=session.reservation_id,
        session=session_out(session),
        message=message,
    )


@router.post("/checkin", response_model=GateResult)
def gate_check_in(data: CheckInIn, db: Session = Depends(get_db)):
    session, message = check_in(db, data.plate, data.lot_id)
    return _gate_result(session, message)


@router.post("/checkout", response_model=GateResult)
def gate_check_out(data: PlateIn, db: Session = Depends(get_db)):
    session = check_out(db, data.plate)
    fee = (session.fee_cents or 0) / 100
    return _gate_result(session, f"Checked out of {session.spot.code}. Fee: ${fee:.2f}")
