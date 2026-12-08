from datetime import datetime, time
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, PlainSerializer, field_validator

from .clock import to_naive_utc
from .models import ReservationStatus, Role, SpotSize, VehicleType
from .security import validate_plate

# Times travel as ISO-8601 UTC ("...Z"); stored as naive UTC.
UTCDateTime = Annotated[
    datetime,
    AfterValidator(to_naive_utc),
    PlainSerializer(lambda d: d.isoformat() + "Z", return_type=str),
]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- auth / users ----------

class PlateMixin(BaseModel):
    plate: str

    @field_validator("plate")
    @classmethod
    def _plate(cls, v: str) -> str:
        return validate_plate(v)


class RegisterIn(PlateMixin):
    name: str = Field(min_length=1, max_length=100)
    phone: str = Field(min_length=5, max_length=30)
    password: str = Field(min_length=6, max_length=72)
    vehicle_type: VehicleType = VehicleType.CAR
    is_ev: bool = False


class LoginIn(BaseModel):
    plate: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class VehicleIn(PlateMixin):
    vehicle_type: VehicleType = VehicleType.CAR
    is_ev: bool = False


class VehicleOut(ORM):
    id: int
    plate: str
    vehicle_type: VehicleType
    is_ev: bool


class UserOut(ORM):
    id: int
    name: str
    phone: str
    role: Role
    vehicles: list[VehicleOut]


# ---------- lots / spots ----------

class LotIn(BaseModel):
    name: str
    address: str = ""
    timezone: str = "UTC"
    open_time: time | None = None
    close_time: time | None = None
    rate_small_cents: int = Field(200, ge=0)
    rate_medium_cents: int = Field(300, ge=0)
    rate_large_cents: int = Field(500, ge=0)


class LotOut(ORM):
    id: int
    name: str
    address: str
    timezone: str
    open_time: time | None
    close_time: time | None
    rate_small_cents: int
    rate_medium_cents: int
    rate_large_cents: int


class LotSummary(LotOut):
    total_spots: int
    free_next_hour: int
    free_by_size: dict[SpotSize, int]


class FloorIn(BaseModel):
    level: int
    name: str


class FloorOut(ORM):
    id: int
    lot_id: int
    level: int
    name: str


class SpotsBulkIn(BaseModel):
    count: int = Field(ge=1, le=500)
    size: SpotSize = SpotSize.MEDIUM
    has_charger: bool = False
    prefix: str | None = None  # defaults to floor name, e.g. "B1" -> B1-001


class SpotOut(ORM):
    id: int
    code: str
    size: SpotSize
    has_charger: bool
    is_active: bool


class FloorAvailability(BaseModel):
    floor: FloorOut
    spots: list[SpotOut]


class AvailabilityOut(BaseModel):
    lot_id: int
    start_at: UTCDateTime
    end_at: UTCDateTime
    vehicle_type: VehicleType | None
    total_free: int
    floors: list[FloorAvailability]


# ---------- reservations / sessions ----------

class ReservationIn(BaseModel):
    lot_id: int
    vehicle_id: int
    start_at: UTCDateTime
    end_at: UTCDateTime
    spot_id: int | None = None  # None = assign any free compatible spot
    ev_only: bool = False


class SessionOut(ORM):
    id: int
    spot_id: int
    check_in_at: UTCDateTime
    expected_end_at: UTCDateTime
    check_out_at: UTCDateTime | None
    hourly_rate_cents: int
    fee_cents: int | None
    running_fee_cents: int | None = None  # filled in for open sessions


class ReservationOut(BaseModel):
    id: int
    status: ReservationStatus
    start_at: UTCDateTime
    end_at: UTCDateTime
    created_at: UTCDateTime
    vehicle: VehicleOut
    spot: SpotOut
    floor: FloorOut
    lot: LotOut
    session: SessionOut | None


# ---------- admin ----------

class PlateIn(PlateMixin):
    pass


class GateResult(BaseModel):
    plate: str
    spot_code: str
    floor_name: str
    lot_name: str
    reservation_id: int | None
    session: SessionOut
    message: str


class SpotStatusOut(BaseModel):
    id: int
    code: str
    size: SpotSize
    has_charger: bool
    is_active: bool
    status: str  # AVAILABLE | BOOKED | OCCUPIED | INACTIVE
    plate: str | None = None
    since: UTCDateTime | None = None
    until: UTCDateTime | None = None
    reservation_id: int | None = None
    session_id: int | None = None
    next_reservation_at: UTCDateTime | None = None


class FloorStatusOut(BaseModel):
    floor: FloorOut
    counts: dict[str, int]
    spots: list[SpotStatusOut]


class LotStatusOut(BaseModel):
    lot: LotOut
    as_of: UTCDateTime
    booked_window_minutes: int
    counts: dict[str, int]
    floors: list[FloorStatusOut]


class AdminReservationOut(ReservationOut):
    user_name: str
    user_phone: str


class AdminSessionOut(SessionOut):
    plate: str
    spot_code: str
    floor_name: str
    lot_id: int
    reservation_id: int | None


class CheckInIn(PlateMixin):
    lot_id: int


class SpotPatch(BaseModel):
    is_active: bool | None = None
    has_charger: bool | None = None
