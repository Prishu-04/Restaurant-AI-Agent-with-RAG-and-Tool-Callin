import { proxyToFastAPI } from "@/lib/server/fastapi-proxy";

export const runtime = "nodejs";

export function POST(request: Request) {
  return proxyToFastAPI(request, "reservationCancellationProposal");
}
