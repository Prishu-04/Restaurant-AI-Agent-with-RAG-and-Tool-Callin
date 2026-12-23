import { proxyToFastAPI } from "@/lib/server/fastapi-proxy";

export const runtime = "nodejs";

export async function POST(request: Request, context: { params: Promise<{ actionId: string }> }) {
  const { actionId } = await context.params;
  return proxyToFastAPI(request, "confirmAction", actionId);
}
