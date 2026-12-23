export type StaffRole = "staff_viewer" | "staff_operator";
export type StaffSession = { staff_id: string; username: string; display_name: string; role: StaffRole; expires_at: string; request_id: string };
export type StaffOverview = { handoffs_open: number; handoffs_in_progress: number; handoffs_resolved: number; reservations_confirmed: number; reservations_cancelled: number; request_id: string };
export type StaffHandoff = { id: string; status: "open" | "in_progress" | "resolved"; reason: string; summary: string; created_at: string; assigned_staff_id: string | null };
export type StaffReservation = { id: string; reservation_code: string; party_size: number; starts_at: string; status: "confirmed" | "cancelled" | "completed" | "no_show" };
export type StaffActivity = { id: string; event_type: string; entity_type: string; entity_id: string | null; outcome: string; created_at: string };

export class StaffApiError extends Error {
  constructor(message: string, readonly status: number) { super(message); this.name = "StaffApiError"; }
}

async function staffRequest<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      ...init,
      cache: "no-store",
      headers: { ...(init?.body ? { "content-type": "application/json" } : {}), ...init?.headers },
    });
  } catch {
    throw new StaffApiError("The staff service could not be reached.", 503);
  }
  if (response.status === 401 && typeof window !== "undefined") {
    window.dispatchEvent(new Event("staff-session-expired"));
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => null) as { error?: { message?: string } } | null;
    throw new StaffApiError(payload?.error?.message ?? "The request could not be completed.", response.status);
  }
  if (response.status === 204) return undefined as T;
  return await response.json() as T;
}

export const getStaffOverview = () => staffRequest<StaffOverview>("/api/staff/overview");
export async function getHandoffs(status: string) {
  const params = new URLSearchParams();
  if (status !== "all") params.set("status", status);
  return staffRequest<{ items: StaffHandoff[]; request_id: string }>(`/api/staff/handoffs${params.size ? `?${params}` : ""}`);
}
export async function getHandoff(id: string) { return staffRequest<StaffHandoff>(`/api/staff/handoffs/${encodeURIComponent(id)}`); }
export async function assignHandoff(id: string) { return staffRequest<StaffHandoff>(`/api/staff/handoffs/${encodeURIComponent(id)}/assign`, { method: "POST", body: "{}" }); }
export async function resolveHandoff(id: string) { return staffRequest<StaffHandoff>(`/api/staff/handoffs/${encodeURIComponent(id)}/resolve`, { method: "POST", body: "{}" }); }
export async function getReservations(query: string) {
  const params = new URLSearchParams();
  if (query.trim()) params.set("query", query.trim());
  return staffRequest<{ items: StaffReservation[]; request_id: string }>(`/api/staff/reservations${params.size ? `?${params}` : ""}`);
}
export async function getReservation(id: string) {
  return staffRequest<StaffReservation>(`/api/staff/reservations/${encodeURIComponent(id)}`);
}
export const getStaffActivity = () => staffRequest<{ items: StaffActivity[]; request_id: string }>("/api/staff/activity");
