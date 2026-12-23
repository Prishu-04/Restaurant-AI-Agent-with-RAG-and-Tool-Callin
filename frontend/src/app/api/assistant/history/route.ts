import { proxyToFastAPI } from "@/lib/server/fastapi-proxy";

export const runtime = "nodejs";

export function GET(request: Request) {
  return proxyToFastAPI(request, "history");
}
