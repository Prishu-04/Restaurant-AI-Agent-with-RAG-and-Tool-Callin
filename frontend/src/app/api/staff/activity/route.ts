import { staffBackendRequest, staffPath } from "@/lib/server/staff-proxy";

export const runtime = "nodejs";

export function GET(request: Request) {
  const limit = new URL(request.url).searchParams.get("limit");
  const suffix = limit && /^\d{1,3}$/.test(limit) ? `?limit=${limit}` : "";
  return staffBackendRequest(request, "GET", `${staffPath("activity")}${suffix}`);
}
