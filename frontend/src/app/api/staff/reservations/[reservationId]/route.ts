import { reservationPath, staffBackendRequest } from "@/lib/server/staff-proxy";

export const runtime = "nodejs";

export async function GET(request: Request, context: { params: Promise<{ reservationId: string }> }) {
  const { reservationId } = await context.params;
  const path = reservationPath(reservationId);
  return path
    ? staffBackendRequest(request, "GET", path)
    : Response.json({ error: { code: "invalid_id", message: "Invalid reservation reference." } }, { status: 400 });
}
