export type VehicleType = "MOTORCYCLE" | "CAR" | "LARGE";
export type SpotSize = "SMALL" | "MEDIUM" | "LARGE";
export type ReservationStatus = "CONFIRMED" | "CHECKED_IN" | "COMPLETED" | "CANCELLED" | "EXPIRED";

export interface Vehicle { id: number; plate: string; vehicle_type: VehicleType; is_ev: boolean }
export interface User { id: number; name: string; phone: string; role: "driver" | "admin"; vehicles: Vehicle[] }

export interface Lot {
  id: number; name: string; address: string; timezone: string;
  open_time: string | null; close_time: string | null;
  rate_small_cents: number; rate_medium_cents: number; rate_large_cents: number;
}
export interface LotSummary extends Lot {
  total_spots: number; free_next_hour: number; free_by_size: Record<SpotSize, number>;
}
export interface Floor { id: number; lot_id: number; level: number; name: string }
export interface Spot { id: number; code: string; size: SpotSize; has_charger: boolean; is_active: boolean }
export interface Availability {
  lot_id: number; start_at: string; end_at: string; total_free: number;
  floors: { floor: Floor; spots: Spot[] }[];
}
export interface ParkingSession {
  id: number; spot_id: number; check_in_at: string; expected_end_at: string;
  check_out_at: string | null; hourly_rate_cents: number; fee_cents: number | null;
  running_fee_cents: number | null;
}
export interface Reservation {
  id: number; status: ReservationStatus; start_at: string; end_at: string; created_at: string;
  vehicle: Vehicle; spot: Spot; floor: Floor; lot: Lot; session: ParkingSession | null;
}
