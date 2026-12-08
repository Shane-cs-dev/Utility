"""Create demo data: two lots with floors and spots, an admin, and a demo driver.

Usage: python seed.py            (adds data if the DB is empty)
       python seed.py --reset    (drops and recreates all tables first)
"""
import os
import sys
from datetime import time

from sqlalchemy import select

from app.db import Base, SessionLocal, engine
from app.models import Floor, ParkingLot, Role, Spot, SpotSize, User, Vehicle, VehicleType
from app.security import hash_password

ADMIN_PLATE = os.getenv("PARKING_ADMIN_PLATE", "ADMIN1")
ADMIN_PASSWORD = os.getenv("PARKING_ADMIN_PASSWORD", "admin123")


def add_floor(db, lot, level, name, layout):
    floor = Floor(lot=lot, level=level, name=name)
    db.add(floor)
    n = 1
    for size, count, charger in layout:
        for _ in range(count):
            db.add(Spot(floor=floor, code=f"{name}-{n:03d}", size=size, has_charger=charger))
            n += 1


def main() -> None:
    if "--reset" in sys.argv:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.scalar(select(ParkingLot)) is not None:
        print("Database already has data; use --reset to start over.")
        return

    downtown = ParkingLot(
        name="Downtown Garage", address="100 Main St", timezone="America/Los_Angeles",
        rate_small_cents=200, rate_medium_cents=350, rate_large_cents=600,
    )
    add_floor(db, downtown, -1, "B1", [(SpotSize.SMALL, 6, False), (SpotSize.MEDIUM, 14, False), (SpotSize.LARGE, 4, False)])
    add_floor(db, downtown, 1, "L1", [(SpotSize.MEDIUM, 12, False), (SpotSize.MEDIUM, 4, True), (SpotSize.LARGE, 4, False)])
    add_floor(db, downtown, 2, "L2", [(SpotSize.SMALL, 4, False), (SpotSize.MEDIUM, 16, False)])

    mall = ParkingLot(
        name="Riverside Mall", address="2 River Rd", timezone="America/Los_Angeles",
        open_time=time(7, 0), close_time=time(23, 0),
        rate_small_cents=100, rate_medium_cents=200, rate_large_cents=400,
    )
    add_floor(db, mall, 1, "P1", [(SpotSize.MEDIUM, 18, False), (SpotSize.MEDIUM, 2, True), (SpotSize.LARGE, 4, False)])

    admin = User(name="Lot Admin", phone="555-0100", password_hash=hash_password(ADMIN_PASSWORD), role=Role.ADMIN)
    admin.vehicles.append(Vehicle(plate=ADMIN_PLATE, vehicle_type=VehicleType.CAR))
    driver = User(name="Demo Driver", phone="555-0101", password_hash=hash_password("demo123"))
    driver.vehicles.append(Vehicle(plate="DEMO123", vehicle_type=VehicleType.CAR, is_ev=True))

    db.add_all([downtown, mall, admin, driver])
    db.commit()
    print("Seeded 2 lots.")
    print(f"  Admin login : plate {ADMIN_PLATE} / password {ADMIN_PASSWORD}")
    print("  Driver login: plate DEMO123 / password demo123")


if __name__ == "__main__":
    main()
