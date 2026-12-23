import { proxyToFastAPI } from "@/lib/server/fastapi-proxy";

export const runtime = "nodejs";

export async function POST(request: Request, context: RouteContext<"/api/reservations/actions/[actionId]/confirm">) {
  const { actionId } = await context.params;
  return proxyToFastAPI(request, "confirmAction", actionId);
}
