import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { StaffWorkspaceShell } from "@/components/staff/staff-workspace-shell";
import { staffBackendRequest, staffPath } from "@/lib/server/staff-proxy";
import type { StaffSession } from "@/lib/staff-api";

export const dynamic = "force-dynamic";

export default async function ProtectedStaffLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  const jar = await cookies();
  const sessionToken = jar.get("staff_session")?.value;
  const csrfToken = jar.get("staff_csrf")?.value;
  if (!sessionToken || !csrfToken) redirect("/staff/sign-in");

  const request = new Request("http://staff.internal/api/staff/session", {
    headers: { cookie: `staff_session=${encodeURIComponent(sessionToken)}; staff_csrf=${encodeURIComponent(csrfToken)}` },
  });
  const response = await staffBackendRequest(request, "GET", staffPath("session"));
  if (!response.ok) redirect("/staff/sign-in?expired=1");
  const session = await response.json() as StaffSession;
  if (session.role !== "staff_viewer" && session.role !== "staff_operator") redirect("/staff/sign-in");
  return <StaffWorkspaceShell displayName={session.display_name} role={session.role}>{children}</StaffWorkspaceShell>;
}
