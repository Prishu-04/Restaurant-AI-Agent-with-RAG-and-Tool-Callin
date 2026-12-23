import { staffBackendRequest, staffPath } from "@/lib/server/staff-proxy";

export const runtime = "nodejs";

export function POST(request: Request) {
  return staffBackendRequest(request, "POST", staffPath("session"));
}

export function GET(request: Request) {
  return staffBackendRequest(request, "GET", staffPath("session"));
}

export function DELETE(request: Request) {
  return staffBackendRequest(request, "DELETE", staffPath("session"));
}
