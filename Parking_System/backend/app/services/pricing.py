import math
from datetime import datetime, timedelta

from ..config import settings

HOUR = timedelta(hours=1)


def _hours_up(delta: timedelta) -> int:
    if delta <= timedelta(0):
        return 0
    return math.ceil(delta / HOUR)


def compute_fee(
    check_in: datetime,
    check_out: datetime,
    hourly_cents: int,
    reserved_end: datetime | None = None,
) -> int:
    """Fee in cents for a stay.

    - Stays up to FREE_MINUTES are free.
    - Time is billed in whole hours, rounded up.
    - For reservations, time after the reserved end is billed separately at
      OVERSTAY_MULTIPLIER x the hourly rate (also rounded up to whole hours).
    """
    total = check_out - check_in
    if total <= timedelta(minutes=settings.FREE_MINUTES):
        return 0

    if reserved_end is not None and check_out > reserved_end:
        regular = max(reserved_end - check_in, timedelta(0))
        overstay = check_out - max(reserved_end, check_in)
    else:
        regular, overstay = total, timedelta(0)

    fee = _hours_up(regular) * hourly_cents
    fee += math.ceil(_hours_up(overstay) * hourly_cents * settings.OVERSTAY_MULTIPLIER)
    return fee
