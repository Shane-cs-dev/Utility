from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..clock import utcnow
from ..db import get_db
from ..errors import NotFound
from ..models import Reservation, User
from ..schemas import ReservationIn, ReservationOut
from ..security import get_current_user
from ..serializers import reservation_out
from ..services.availability import expire_no_shows
from ..services.reservations import cancel_reservation, create_reservation

router = APIRouter(prefix="/reservations", tags=["reservations"])


@router.post("", response_model=ReservationOut, status_code=201)
def create(data: ReservationIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = create_reservation(
        db, user, data.lot_id, data.vehicle_id, data.start_at, data.end_at, data.spot_id, data.ev_only
    )
    return reservation_out(r)


@router.get("", response_model=list[ReservationOut])
def mine(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    now = utcnow()
    expire_no_shows(db, now)
    db.commit()
    rows = db.scalars(
        select(Reservation).where(Reservation.user_id == user.id).order_by(Reservation.start_at.desc())
    )
    return [reservation_out(r, now) for r in rows]


@router.get("/{reservation_id}", response_model=ReservationOut)
def get_one(reservation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    expire_no_shows(db)
    db.commit()
    r = db.get(Reservation, reservation_id)
    if r is None or r.user_id != user.id:
        raise NotFound("Reservation not found")
    return reservation_out(r)


@router.post("/{reservation_id}/cancel", response_model=ReservationOut)
def cancel(reservation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return reservation_out(cancel_reservation(db, user, reservation_id))
