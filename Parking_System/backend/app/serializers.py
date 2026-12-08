from datetime import datetime

from .clock import utcnow
from .models import ParkingSession, Reservation
from .schemas import (
    AdminReservationOut,
    AdminSessionOut,
    FloorOut,
    LotOut,
    ReservationOut,
    SessionOut,
    SpotOut,
    VehicleOut,
)
from .services.sessions import running_fee


def session_out(session: ParkingSession, now: datetime | None = None) -> SessionOut:
    out = SessionOut.model_validate(session)
    if session.check_out_at is None:
        out.running_fee_cents = running_fee(session, now or utcnow())
    return out


def reservation_out(r: Reservation, now: datetime | None = None) -> ReservationOut:
    floor = r.spot.floor
    return ReservationOut(
        id=r.id,
        status=r.status,
        start_at=r.start_at,
        end_at=r.end_at,
        created_at=r.created_at,
        vehicle=VehicleOut.model_validate(r.vehicle),
        spot=SpotOut.model_validate(r.spot),
        floor=FloorOut.model_validate(floor),
        lot=LotOut.model_validate(floor.lot),
        session=session_out(r.session, now) if r.session else None,
    )


def admin_reservation_out(r: Reservation, now: datetime | None = None) -> AdminReservationOut:
    base = reservation_out(r, now)
    return AdminReservationOut(**base.model_dump(), user_name=r.user.name, user_phone=r.user.phone)


def admin_session_out(s: ParkingSession, now: datetime | None = None) -> AdminSessionOut:
    base = session_out(s, now)
    return AdminSessionOut(
        **base.model_dump(),
        plate=s.vehicle.plate,
        spot_code=s.spot.code,
        floor_name=s.spot.floor.name,
        lot_id=s.spot.floor.lot_id,
        reservation_id=s.reservation_id,
    )
