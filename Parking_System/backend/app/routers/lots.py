from collections import Counter, defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..clock import utcnow
from ..db import get_db
from ..errors import NotFound
from ..models import ParkingLot, SpotSize, User, Vehicle
from ..schemas import (
    AvailabilityOut,
    FloorAvailability,
    FloorOut,
    LotOut,
    LotSummary,
    SpotOut,
    UTCDateTime,
)
from ..services.availability import expire_no_shows, free_spots, lot_spots
from ..services.reservations import validate_window
from ..security import get_current_user

router = APIRouter(prefix="/lots", tags=["lots"])


def _get_lot(db: Session, lot_id: int) -> ParkingLot:
    lot = db.get(ParkingLot, lot_id)
    if lot is None:
        raise NotFound("Parking lot not found")
    return lot


@router.get("", response_model=list[LotSummary])
def list_lots(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    now = utcnow()
    expire_no_shows(db, now)
    db.commit()
    out = []
    for lot in db.scalars(select(ParkingLot).order_by(ParkingLot.name)):
        free = free_spots(db, lot.id, now, now + timedelta(hours=1), now=now)
        by_size = Counter(s.size for s in free)
        out.append(
            LotSummary(
                **LotOut.model_validate(lot).model_dump(),
                total_spots=sum(1 for s in lot_spots(db, lot.id) if s.is_active),
                free_next_hour=len(free),
                free_by_size={size: by_size.get(size, 0) for size in SpotSize},
            )
        )
    return out


@router.get("/{lot_id}", response_model=LotOut)
def get_lot(lot_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return _get_lot(db, lot_id)


@router.get("/{lot_id}/availability", response_model=AvailabilityOut)
def availability(
    lot_id: int,
    start: UTCDateTime,
    end: UTCDateTime,
    vehicle_id: int | None = None,
    ev_only: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    lot = _get_lot(db, lot_id)
    now = utcnow()
    validate_window(start, end, now)
    vehicle_type = None
    if vehicle_id is not None:
        vehicle = db.get(Vehicle, vehicle_id)
        if vehicle is None or vehicle.user_id != user.id:
            raise NotFound("Vehicle not found")
        vehicle_type = vehicle.vehicle_type
    expire_no_shows(db, now)
    db.commit()
    spots = free_spots(db, lot.id, start, end, vehicle_type, ev_only, now)

    grouped = defaultdict(list)
    floors = {}
    for s in spots:
        floors[s.floor.id] = s.floor
        grouped[s.floor.id].append(SpotOut.model_validate(s))
    return AvailabilityOut(
        lot_id=lot.id,
        start_at=start,
        end_at=end,
        vehicle_type=vehicle_type,
        total_free=len(spots),
        floors=[
            FloorAvailability(floor=FloorOut.model_validate(floors[fid]), spots=grouped[fid])
            for fid in sorted(floors, key=lambda fid: floors[fid].level)
        ],
    )
