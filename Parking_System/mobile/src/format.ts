import type { Lot, ReservationStatus, SpotSize, VehicleType } from "./types";

export const money = (cents: number | null | undefined) => `$${((cents ?? 0) / 100).toFixed(2)}`;

export const timeOf = (iso: string | Date) =>
  new Date(iso).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });

export const dayOf = (iso: string | Date) =>
  new Date(iso).toLocaleDateString([], { weekday: "short", month: "short", day: "numeric" });

export const range = (start: string, end: string) => `${dayOf(start)} · ${timeOf(start)} – ${timeOf(end)}`;

export const rateFor = (lot: Lot, size: SpotSize) =>
  ({ SMALL: lot.rate_small_cents, MEDIUM: lot.rate_medium_cents, LARGE: lot.rate_large_cents })[size];

export const SIZE_LABEL: Record<SpotSize, string> = { SMALL: "Small", MEDIUM: "Standard", LARGE: "Large" };
export const VEHICLE_LABEL: Record<VehicleType, string> = { MOTORCYCLE: "Motorcycle", CAR: "Car", LARGE: "Large vehicle" };

export const STATUS_LABEL: Record<ReservationStatus, string> = {
  CONFIRMED: "Booked", CHECKED_IN: "Parked", COMPLETED: "Completed", CANCELLED: "Cancelled", EXPIRED: "Expired",
};

export const hours = (lot: Lot) =>
  lot.open_time && lot.close_time ? `${lot.open_time.slice(0, 5)}–${lot.close_time.slice(0, 5)}` : "Open 24h";
