from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..errors import Conflict
from ..models import Role, User, Vehicle
from ..schemas import LoginIn, RegisterIn, TokenOut
from ..security import create_token, hash_password, normalize_plate, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.scalar(select(Vehicle).where(Vehicle.plate == data.plate)) is not None:
        raise Conflict(f"Plate {data.plate} is already registered")
    user = User(name=data.name, phone=data.phone, password_hash=hash_password(data.password), role=Role.DRIVER)
    user.vehicles.append(Vehicle(plate=data.plate, vehicle_type=data.vehicle_type, is_ev=data.is_ev))
    db.add(user)
    db.commit()
    return TokenOut(access_token=create_token(user))


def _authenticate(db: Session, plate: str, password: str) -> User:
    vehicle = db.scalar(select(Vehicle).where(Vehicle.plate == normalize_plate(plate)))
    if vehicle is None or not verify_password(password, vehicle.owner.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Wrong plate or password")
    return vehicle.owner


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    return TokenOut(access_token=create_token(_authenticate(db, data.plate, data.password)))


@router.post("/token", response_model=TokenOut, include_in_schema=False)
def token(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """OAuth2 form login so the Authorize button in /docs works (username = plate)."""
    return TokenOut(access_token=create_token(_authenticate(db, form.username, form.password)))
