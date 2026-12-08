from datetime import timedelta

from app.models import Reservation, ReservationStatus, Role, VehicleType

from .conftest import auth, iso, make_user


def reserve(client, user, lot, start, end, **extra):
    body = {
        "lot_id": lot.id,
        "vehicle_id": user.vehicles[0].id,
        "start_at": iso(start),
        "end_at": iso(end),
        **extra,
    }
    return client.post("/api/reservations", json=body, headers=auth(user))


# ---------- auth ----------

def test_register_login_and_duplicate_plate(client):
    body = {"name": "Ann", "phone": "555-1234", "password": "secret1", "plate": "abc-123"}
    r = client.post("/api/auth/register", json=body)
    assert r.status_code == 201
    token = r.json()["access_token"]

    me = client.get("/api/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["vehicles"][0]["plate"] == "ABC123"  # normalized

    # Same plate written differently is still a duplicate
    r = client.post("/api/auth/register", json={**body, "plate": "ABC 123"})
    assert r.status_code == 409

    assert client.post("/api/auth/login", json={"plate": "abc123", "password": "secret1"}).status_code == 200
    assert client.post("/api/auth/login", json={"plate": "abc123", "password": "nope"}).status_code == 401


def test_invalid_plate_rejected(client):
    r = client.post(
        "/api/auth/register",
        json={"name": "A", "phone": "555-1234", "password": "secret1", "plate": "!"},
    )
    assert r.status_code == 422


def test_admin_routes_require_admin(client, db, lot):
    driver = make_user(db, "DRV1")
    admin = make_user(db, "ADM1", role=Role.ADMIN)
    assert client.get(f"/api/admin/lots/{lot.id}/status").status_code == 401
    assert client.get(f"/api/admin/lots/{lot.id}/status", headers=auth(driver)).status_code == 403
    assert client.get(f"/api/admin/lots/{lot.id}/status", headers=auth(admin)).status_code == 200


# ---------- availability & reservations ----------

def test_availability_filters_by_vehicle_size(client, db, lot, tomorrow):
    car = make_user(db, "CAR1")
    truck = make_user(db, "TRUCK1", VehicleType.LARGE)
    bike = make_user(db, "BIKE1", VehicleType.MOTORCYCLE)

    def free_codes(user):
        r = client.get(
            f"/api/lots/{lot.id}/availability",
            params={"start": iso(tomorrow), "end": iso(tomorrow + timedelta(hours=2)), "vehicle_id": user.vehicles[0].id},
            headers=auth(user),
        )
        assert r.status_code == 200, r.text
        return {s["code"] for f in r.json()["floors"] for s in f["spots"]}

    assert free_codes(car) == {"M-001", "M-002", "L-001"}
    assert free_codes(truck) == {"L-001"}
    assert free_codes(bike) == {"S-001", "M-001", "M-002", "L-001"}


def test_reserve_and_double_booking_rejected(client, db, lot, tomorrow):
    a = make_user(db, "AAA1")
    b = make_user(db, "BBB1")
    start, end = tomorrow, tomorrow + timedelta(hours=2)

    r = reserve(client, a, lot, start, end)
    assert r.status_code == 201, r.text
    spot_id = r.json()["spot"]["id"]
    assert r.json()["spot"]["code"] == "M-001"  # best fit: medium, non-charger, for a non-EV car

    # Same spot, overlapping window -> conflict
    r = reserve(client, b, lot, start + timedelta(hours=1), end + timedelta(hours=1), spot_id=spot_id)
    assert r.status_code == 409

    # Back-to-back on the same spot is fine
    r = reserve(client, b, lot, end, end + timedelta(hours=1), spot_id=spot_id)
    assert r.status_code == 201, r.text


def test_vehicle_cannot_hold_two_overlapping_reservations(client, db, lot, tomorrow):
    a = make_user(db, "AAA1")
    assert reserve(client, a, lot, tomorrow, tomorrow + timedelta(hours=2)).status_code == 201
    r = reserve(client, a, lot, tomorrow + timedelta(hours=1), tomorrow + timedelta(hours=3))
    assert r.status_code == 409


def test_lot_fills_up(client, db, lot, tomorrow):
    trucks = [make_user(db, f"TRK{i}", VehicleType.LARGE) for i in range(2)]
    window = (tomorrow, tomorrow + timedelta(hours=1))
    assert reserve(client, trucks[0], lot, *window).status_code == 201
    r = reserve(client, trucks[1], lot, *window)
    assert r.status_code == 409
    assert "No free spots" in r.json()["detail"]


def test_incompatible_spot_rejected(client, db, lot, tomorrow):
    truck = make_user(db, "TRK1", VehicleType.LARGE)
    small = next(s for s in lot.floors[0].spots if s.code == "M-001")
    r = reserve(client, truck, lot, tomorrow, tomorrow + timedelta(hours=1), spot_id=small.id)
    assert r.status_code == 400


def test_window_validation(client, db, lot, tomorrow):
    a = make_user(db, "AAA1")
    assert reserve(client, a, lot, tomorrow, tomorrow).status_code == 400
    assert reserve(client, a, lot, tomorrow - timedelta(days=2), tomorrow - timedelta(days=1)).status_code == 400
    assert reserve(client, a, lot, tomorrow, tomorrow + timedelta(hours=25)).status_code == 400


def test_cancel_frees_spot(client, db, lot, tomorrow):
    a = make_user(db, "AAA1")
    truck = make_user(db, "TRK1", VehicleType.LARGE)
    truck2 = make_user(db, "TRK2", VehicleType.LARGE)
    window = (tomorrow, tomorrow + timedelta(hours=1))
    rid = reserve(client, truck, lot, *window).json()["id"]
    assert reserve(client, truck2, lot, *window).status_code == 409

    assert client.post(f"/api/reservations/{rid}/cancel", headers=auth(a)).status_code == 404  # not owner
    r = client.post(f"/api/reservations/{rid}/cancel", headers=auth(truck))
    assert r.status_code == 200 and r.json()["status"] == "CANCELLED"
    assert reserve(client, truck2, lot, *window).status_code == 201


# ---------- tracking, check-in/out ----------

def test_full_flow_booked_occupied_checkout(client, db, lot):
    from app.clock import utcnow

    admin = make_user(db, "ADM1", role=Role.ADMIN)
    driver = make_user(db, "DRV1")
    start = utcnow() + timedelta(minutes=5)
    r = reserve(client, driver, lot, start, start + timedelta(hours=2))
    assert r.status_code == 201, r.text
    code = r.json()["spot"]["code"]

    def spot_status():
        s = client.get(f"/api/admin/lots/{lot.id}/status", headers=auth(admin)).json()
        return {sp["code"]: sp for f in s["floors"] for sp in f["spots"]}, s["counts"]

    spots, counts = spot_status()
    assert spots[code]["status"] == "BOOKED" and spots[code]["plate"] == "DRV1"
    assert counts["BOOKED"] == 1 and counts["TOTAL"] == 4

    # Arrives 5 minutes early -> within the early check-in window
    r = client.post("/api/admin/checkin", json={"plate": "drv-1", "lot_id": lot.id}, headers=auth(admin))
    assert r.status_code == 200, r.text
    assert r.json()["spot_code"] == code and r.json()["reservation_id"] is not None

    spots, counts = spot_status()
    assert spots[code]["status"] == "OCCUPIED" and counts["OCCUPIED"] == 1

    # Can't check in twice
    r = client.post("/api/admin/checkin", json={"plate": "DRV1", "lot_id": lot.id}, headers=auth(admin))
    assert r.status_code == 409

    # Driver sees CHECKED_IN with a running fee
    mine = client.get("/api/reservations", headers=auth(driver)).json()
    assert mine[0]["status"] == "CHECKED_IN" and mine[0]["session"]["running_fee_cents"] == 0

    r = client.post("/api/admin/checkout", json={"plate": "DRV1"}, headers=auth(admin))
    assert r.status_code == 200
    assert r.json()["session"]["fee_cents"] == 0  # under the free minutes

    spots, _ = spot_status()
    assert spots[code]["status"] == "AVAILABLE"
    mine = client.get("/api/reservations", headers=auth(driver)).json()
    assert mine[0]["status"] == "COMPLETED"


def test_walk_in_and_unknown_plate(client, db, lot):
    admin = make_user(db, "ADM1", role=Role.ADMIN)
    make_user(db, "WALK1", VehicleType.LARGE)
    r = client.post("/api/admin/checkin", json={"plate": "WALK1", "lot_id": lot.id}, headers=auth(admin))
    assert r.status_code == 200, r.text
    assert r.json()["spot_code"] == "L-001" and r.json()["reservation_id"] is None

    r = client.post("/api/admin/checkin", json={"plate": "NOPE99", "lot_id": lot.id}, headers=auth(admin))
    assert r.status_code == 404
    assert client.post("/api/admin/checkout", json={"plate": "NOPE99"}, headers=auth(admin)).status_code == 404


def test_lots_summary(client, db, lot):
    driver = make_user(db, "DRV1")
    r = client.get("/api/lots", headers=auth(driver))
    assert r.status_code == 200
    assert r.json()[0]["free_next_hour"] == 4
    assert r.json()[0]["free_by_size"] == {"SMALL": 1, "MEDIUM": 2, "LARGE": 1}
