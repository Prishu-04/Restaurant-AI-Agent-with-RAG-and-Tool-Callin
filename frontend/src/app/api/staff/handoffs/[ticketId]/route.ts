import { handoffPath, staffBackendRequest } from "@/lib/server/staff-proxy";

export const runtime = "nodejs";

export async function GET(request: Request, context: { params: Promise<{ ticketId: string }> }) {
  const { ticketId } = await context.params;
  const path = handoffPath(ticketId);
  return path ? staffBackendRequest(request, "GET", path) : Response.json({ error: { code: "invalid_id", message: "Invalid handoff reference." } }, { status: 400 });
}
