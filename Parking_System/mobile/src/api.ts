import type { Availability, Lot, LotSummary, Reservation, User, Vehicle, VehicleType } from "./types";

const BASE = (process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000/api").replace(/\/$/, "");

let token: string | null = null;
let onUnauthorized: (() => void) | null = null;

export function setToken(t: string | null) { token = t; }
export function setUnauthorizedHandler(fn: (() => void) | null) { onUnauthorized = fn; }

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(init.headers ?? {}),
      },
    });
  } catch {
    throw new ApiError(0, `Can't reach the server at ${BASE}`);
  }
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && token) onUnauthorized?.();
    const detail = body?.detail;
    const message =
      typeof detail === "string" ? detail
      : Array.isArray(detail) ? detail.map((d: any) => d.msg).join("\n")
      : `Request failed (${res.status})`;
    throw new ApiError(res.status, message);
  }
  return body as T;
}

const post = <T>(path: string, data?: unknown) =>
  request<T>(path, { method: "POST", body: data === undefined ? undefined : JSON.stringify(data) });

export const api = {
  register: (data: { name: string; phone: string; password: string; plate: string; vehicle_type: VehicleType; is_ev: boolean }) =>
    post<{ access_token: string }>("/auth/register", data),
  login: (plate: string, password: string) => post<{ access_token: string }>("/auth/login", { plate, password }),

  me: () => request<User>("/me"),
  addVehicle: (data: { plate: string; vehicle_type: VehicleType; is_ev: boolean }) => post<Vehicle>("/me/vehicles", data),

  lots: () => request<LotSummary[]>("/lots"),
  lot: (id: number) => request<Lot>(`/lots/${id}`),
  availability: (lotId: number, start: Date, end: Date, vehicleId: number) => {
    const q = new URLSearchParams({ start: start.toISOString(), end: end.toISOString(), vehicle_id: String(vehicleId) });
    return request<Availability>(`/lots/${lotId}/availability?${q}`);
  },

  reservations: () => request<Reservation[]>("/reservations"),
  reservation: (id: number) => request<Reservation>(`/reservations/${id}`),
  reserve: (data: { lot_id: number; vehicle_id: number; start_at: string; end_at: string; spot_id?: number }) =>
    post<Reservation>("/reservations", data),
  cancel: (id: number) => post<Reservation>(`/reservations/${id}/cancel`),
};
