import { proxyToFastAPI } from "@/lib/server/fastapi-proxy";

export const runtime = "nodejs";

export async function GET(request: Request, context: RouteContext<"/api/reservations/actions/[actionId]">) {
  const { actionId } = await context.params;
  return proxyToFastAPI(request, "actionStatus", actionId);
}
