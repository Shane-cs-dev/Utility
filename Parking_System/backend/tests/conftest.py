import os

os.environ["PARKING_DATABASE_URL"] = "sqlite://"  # never touch the real DB file in tests

from datetime import timedelta  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.clock import utcnow  # noqa: E402
from app.db import Base, get_db, make_engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Floor, ParkingLot, Role, Spot, SpotSize, User, Vehicle, VehicleType  # noqa: E402
from app.security import create_token, hash_password  # noqa: E402


@pytest.fixture()
def db():
    engine = make_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture()
def lot(db):
    """One lot, one floor: SMALL S-001, MEDIUM M-001/M-002 (M-002 has a charger), LARGE L-001."""
    lot = ParkingLot(name="Test Lot", rate_small_cents=100, rate_medium_cents=200, rate_large_cents=400)
    floor = Floor(lot=lot, level=1, name="F1")
    db.add_all(
        [
            lot,
            floor,
            Spot(floor=floor, code="S-001", size=SpotSize.SMALL),
            Spot(floor=floor, code="M-001", size=SpotSize.MEDIUM),
            Spot(floor=floor, code="M-002", size=SpotSize.MEDIUM, has_charger=True),
            Spot(floor=floor, code="L-001", size=SpotSize.LARGE),
        ]
    )
    db.commit()
    return lot


def make_user(db, plate, vehicle_type=VehicleType.CAR, role=Role.DRIVER, is_ev=False):
    user = User(name=plate, phone="555-0000", password_hash=hash_password("secret1"), role=role)
    user.vehicles.append(Vehicle(plate=plate, vehicle_type=vehicle_type, is_ev=is_ev))
    db.add(user)
    db.commit()
    return user


@pytest.fixture()
def client(db):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c


def auth(user) -> dict:
    return {"Authorization": f"Bearer {create_token(user)}"}


def iso(dt) -> str:
    return dt.isoformat() + "Z"


@pytest.fixture()
def tomorrow():
    """A whole-hour UTC time a day from now, safely in the future for API validation."""
    return (utcnow() + timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
