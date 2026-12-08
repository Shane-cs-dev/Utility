# Parking System

A parking reservation product with two parts:

- **`mobile/`**: Expo (React Native) app for drivers. Register with a license plate, see free spots in each lot, and reserve a spot for a time window.
- **`backend/`**: FastAPI service that tracks which spots are **booked** and **occupied**, checks vehicles in and out by plate, and charges fees. It also serves an admin dashboard at `/admin`.

## Quick start

### Backend
```bash
cd Parking_System/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python seed.py                      # demo lots + logins (use --reset to start over)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- API docs: http://localhost:8000/docs. Click **Authorize** and use a plate as the username.
- Admin dashboard: http://localhost:8000/admin
- Demo logins: admin `ADMIN1` / `admin123`, driver `DEMO123` / `demo123`
- Tests: `pytest`

### Mobile app
Requires Node.js 18+.
```bash
cd Parking_System/mobile
npm install
npx expo install --fix              # align native package versions with the installed Expo SDK
cp .env.example .env                # set EXPO_PUBLIC_API_URL (see below)
npx expo start                      # press i for the iOS simulator, a for Android, or scan with Expo Go
```
`EXPO_PUBLIC_API_URL` must be reachable from the device:
- iOS simulator: `http://localhost:8000/api`
- Android emulator: `http://10.0.2.2:8000/api`
- Physical phone: `http://<your computer's LAN IP>:8000/api`. Start uvicorn with `--host 0.0.0.0`.

The Expo Go app from the store only runs the latest Expo SDK. If it reports an SDK mismatch, run `npx expo install expo@latest && npx expo install --fix`.

## How it works

### Spot status
Status is derived from reservations and parking sessions, never stored, so it can't drift out of sync.

| Status | Meaning |
|---|---|
| OCCUPIED | A vehicle is checked in (open parking session). |
| BOOKED | A confirmed reservation overlaps the window being viewed. The dashboard's window defaults to the next hour. |
| AVAILABLE | Neither of the above. |

### Rules
- **Sizes:** motorcycles fit any spot, cars need MEDIUM or LARGE, and large vehicles need LARGE. Auto-assignment picks the smallest spot that fits, and keeps EV-charger spots for EVs.
- **Reservations:**
  - At least 15 minutes and at most 24 hours long, and within the lot's opening hours.
  - One active reservation per vehicle at a time.
  - Windows are half-open, so back-to-back bookings on the same spot are allowed.
- **Double-booking protection:** the availability re-check and the insert run in one transaction. On SQLite that transaction holds the write lock (`BEGIN IMMEDIATE`).
- **No-shows:** a reservation not checked in within 15 minutes of its start becomes EXPIRED and the spot frees up.
- **Check-in** happens at the gate, by plate:
  - A reservation counts if it covers now; arriving up to 15 minutes early is allowed.
  - If the previous driver is still in the reserved spot, the vehicle is moved to another free spot.
  - Vehicles without a reservation are walk-ins and need a spot that is free for the next 2 hours.
- **Fees:**
  - The first 10 minutes are free.
  - After that, time is billed in whole hours, rounded up, at the lot's rate for the spot size.
  - Time past a reservation's end is billed at 1.5×.

All of these values are environment variables (`PARKING_*`) in `backend/app/config.py`.

### API overview (`/api`)
| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login` |
| Me | `GET /me`, `GET/POST /me/vehicles` |
| Lots | `GET /lots`, `GET /lots/{id}`, `GET /lots/{id}/availability?start&end&vehicle_id` |
| Reservations | `POST /reservations`, `GET /reservations`, `GET /reservations/{id}`, `POST /reservations/{id}/cancel` |
| Admin | `POST /admin/lots`, `POST /admin/lots/{id}/floors`, `POST /admin/floors/{id}/spots` (bulk), `PATCH /admin/spots/{id}`, `GET /admin/lots/{id}/status`, `POST /admin/checkin`, `POST /admin/checkout`, `GET /admin/reservations`, `GET /admin/sessions` |

## Before production
- Set `PARKING_JWT_SECRET` and `PARKING_ADMIN_PASSWORD`, and restrict `PARKING_CORS_ORIGINS`.
- Move to Postgres with `PARKING_DATABASE_URL`. Add an exclusion constraint on (spot_id, time range) for holding reservations, because the SQLite write lock no longer applies there. Add Alembic migrations.
- Payments, notifications, and plate-recognition cameras at the gate are not included.
