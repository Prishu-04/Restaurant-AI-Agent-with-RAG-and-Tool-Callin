import { proxyToFastAPI } from "@/lib/server/fastapi-proxy";

export const runtime = "nodejs";

export async function POST(request: Request, context: RouteContext<"/api/reservations/actions/[actionId]/reject">) {
  const { actionId } = await context.params;
  return proxyToFastAPI(request, "rejectAction", actionId);
}
