import { staffBackendRequest, staffPath } from "@/lib/server/staff-proxy";

export const runtime = "nodejs";

export function GET(request: Request) {
  const incoming = new URL(request.url);
  const status = incoming.searchParams.get("status");
  const limit = incoming.searchParams.get("limit");
  const params = new URLSearchParams();
  if (status && ["open", "in_progress", "resolved"].includes(status)) params.set("status", status);
  if (limit && /^\d{1,3}$/.test(limit)) params.set("limit", limit);
  const suffix = params.size ? `?${params.toString()}` : "";
  return staffBackendRequest(request, "GET", `${staffPath("handoffs")}${suffix}`);
}
