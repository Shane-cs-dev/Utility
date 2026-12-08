import enum
from datetime import datetime, time

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .clock import utcnow
from .db import Base


class Role(str, enum.Enum):
    DRIVER = "driver"
    ADMIN = "admin"


class VehicleType(str, enum.Enum):
    MOTORCYCLE = "MOTORCYCLE"
    CAR = "CAR"
    LARGE = "LARGE"


class SpotSize(str, enum.Enum):
    SMALL = "SMALL"
    MEDIUM = "MEDIUM"
    LARGE = "LARGE"


class ReservationStatus(str, enum.Enum):
    CONFIRMED = "CONFIRMED"
    CHECKED_IN = "CHECKED_IN"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


# Which spot sizes each vehicle type fits into.
COMPATIBLE_SIZES: dict[VehicleType, tuple[SpotSize, ...]] = {
    VehicleType.MOTORCYCLE: (SpotSize.SMALL, SpotSize.MEDIUM, SpotSize.LARGE),
    VehicleType.CAR: (SpotSize.MEDIUM, SpotSize.LARGE),
    VehicleType.LARGE: (SpotSize.LARGE,),
}

# Reservations in these states hold their spot.
HOLDING_STATUSES = (ReservationStatus.CONFIRMED, ReservationStatus.CHECKED_IN)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(30))
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.DRIVER)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    vehicles: Mapped[list["Vehicle"]] = relationship(back_populates="owner", order_by="Vehicle.id")


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    plate: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    vehicle_type: Mapped[VehicleType] = mapped_column(Enum(VehicleType))
    is_ev: Mapped[bool] = mapped_column(Boolean, default=False)

    owner: Mapped[User] = relationship(back_populates="vehicles")


class ParkingLot(Base):
    __tablename__ = "parking_lots"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    address: Mapped[str] = mapped_column(String(200), default="")
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    # Opening hours in the lot's local time. Both null = open 24h.
    open_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    close_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    rate_small_cents: Mapped[int] = mapped_column(Integer, default=200)
    rate_medium_cents: Mapped[int] = mapped_column(Integer, default=300)
    rate_large_cents: Mapped[int] = mapped_column(Integer, default=500)

    floors: Mapped[list["Floor"]] = relationship(back_populates="lot", order_by="Floor.level")

    def hourly_rate(self, size: SpotSize) -> int:
        return {
            SpotSize.SMALL: self.rate_small_cents,
            SpotSize.MEDIUM: self.rate_medium_cents,
            SpotSize.LARGE: self.rate_large_cents,
        }[size]


class Floor(Base):
    __tablename__ = "floors"
    __table_args__ = (UniqueConstraint("lot_id", "level"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lot_id: Mapped[int] = mapped_column(ForeignKey("parking_lots.id"), index=True)
    level: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(50))

    lot: Mapped[ParkingLot] = relationship(back_populates="floors")
    spots: Mapped[list["Spot"]] = relationship(back_populates="floor", order_by="Spot.code")


class Spot(Base):
    __tablename__ = "spots"
    __table_args__ = (UniqueConstraint("floor_id", "code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    floor_id: Mapped[int] = mapped_column(ForeignKey("floors.id"), index=True)
    code: Mapped[str] = mapped_column(String(20))
    size: Mapped[SpotSize] = mapped_column(Enum(SpotSize))
    has_charger: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    floor: Mapped[Floor] = relationship(back_populates="spots")


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (Index("ix_reservation_spot_window", "spot_id", "status", "start_at", "end_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), index=True)
    spot_id: Mapped[int] = mapped_column(ForeignKey("spots.id"))
    start_at: Mapped[datetime] = mapped_column(DateTime)
    end_at: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[ReservationStatus] = mapped_column(
        Enum(ReservationStatus), default=ReservationStatus.CONFIRMED, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    user: Mapped[User] = relationship()
    vehicle: Mapped[Vehicle] = relationship()
    spot: Mapped[Spot] = relationship()
    session: Mapped["ParkingSession | None"] = relationship(back_populates="reservation")


class ParkingSession(Base):
    """A vehicle physically parked in a spot (check-in to check-out)."""

    __tablename__ = "parking_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    spot_id: Mapped[int] = mapped_column(ForeignKey("spots.id"), index=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), index=True)
    reservation_id: Mapped[int | None] = mapped_column(ForeignKey("reservations.id"), nullable=True)
    check_in_at: Mapped[datetime] = mapped_column(DateTime)
    # When the spot is expected to be free again (reservation end, or walk-in estimate).
    expected_end_at: Mapped[datetime] = mapped_column(DateTime)
    check_out_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    hourly_rate_cents: Mapped[int] = mapped_column(Integer)
    fee_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)

    spot: Mapped[Spot] = relationship()
    vehicle: Mapped[Vehicle] = relationship()
    reservation: Mapped[Reservation | None] = relationship(back_populates="session")
