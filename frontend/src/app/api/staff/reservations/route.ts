import { staffBackendRequest, staffPath } from "@/lib/server/staff-proxy";

export const runtime = "nodejs";

export function GET(request: Request) {
  const incoming = new URL(request.url);
  const query = incoming.searchParams.get("query")?.trim().slice(0, 32);
  const limit = incoming.searchParams.get("limit");
  const params = new URLSearchParams();
  if (query) params.set("query", query);
  if (limit && /^\d{1,3}$/.test(limit)) params.set("limit", limit);
  const suffix = params.size ? `?${params.toString()}` : "";
  return staffBackendRequest(request, "GET", `${staffPath("reservations")}${suffix}`);
}
