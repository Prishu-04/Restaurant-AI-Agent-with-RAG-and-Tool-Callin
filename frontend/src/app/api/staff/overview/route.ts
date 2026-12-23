import { staffBackendRequest, staffPath } from "@/lib/server/staff-proxy";

export const runtime = "nodejs";

export function GET(request: Request) {
  return staffBackendRequest(request, "GET", staffPath("overview"));
}
