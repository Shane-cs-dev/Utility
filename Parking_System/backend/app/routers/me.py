from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..errors import Conflict
from ..models import User, Vehicle
from ..schemas import UserOut, VehicleIn, VehicleOut
from ..security import get_current_user

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.get("/vehicles", response_model=list[VehicleOut])
def my_vehicles(user: User = Depends(get_current_user)):
    return user.vehicles


@router.post("/vehicles", response_model=VehicleOut, status_code=201)
def add_vehicle(data: VehicleIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if db.scalar(select(Vehicle).where(Vehicle.plate == data.plate)) is not None:
        raise Conflict(f"Plate {data.plate} is already registered")
    vehicle = Vehicle(user_id=user.id, plate=data.plate, vehicle_type=data.vehicle_type, is_ev=data.is_ev)
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle
