import { handoffPath, staffBackendRequest } from "@/lib/server/staff-proxy";

export const runtime = "nodejs";

export async function POST(request: Request, context: { params: Promise<{ ticketId: string }> }) {
  const { ticketId } = await context.params;
  const path = handoffPath(ticketId, "resolve");
  return path ? staffBackendRequest(request, "POST", path) : Response.json({ error: { code: "invalid_id", message: "Invalid handoff reference." } }, { status: 400 });
}
