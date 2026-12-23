"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import type { StaffRole } from "@/lib/staff-api";

const links = [
  { href: "/staff", label: "Overview" },
  { href: "/staff/handoffs", label: "Handoffs" },
  { href: "/staff/reservations", label: "Reservations" },
  { href: "/staff/activity", label: "Activity" },
];

export function StaffWorkspaceShell({ children, displayName, role }: { children: React.ReactNode; displayName: string; role: StaffRole }) {
  const pathname = usePathname();
  const router = useRouter();
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    const onExpired = () => {
      router.replace("/staff/sign-in?expired=1");
      router.refresh();
    };
    window.addEventListener("staff-session-expired", onExpired);
    return () => window.removeEventListener("staff-session-expired", onExpired);
  }, [router]);

  async function logout() {
    setLoggingOut(true);
    try {
      await fetch("/api/staff/session", { method: "DELETE", cache: "no-store" });
    } finally {
      router.replace("/staff/sign-in");
      router.refresh();
    }
  }

  return <div className="staff-workspace">
    <a className="staff-skip-link" href="#staff-main">Skip to staff content</a>
    <header className="staff-header">
      <Link className="staff-brand" href="/staff">Saffron Table <span>Staff</span></Link>
      <div className="staff-identity"><span>{displayName}<small>{role.replace("staff_", "")}</small></span><button type="button" onClick={() => void logout()} disabled={loggingOut}>{loggingOut ? "Signing out…" : "Sign out"}</button></div>
    </header>
    <div className="staff-layout">
      <nav className="staff-nav" aria-label="Staff workspace">
        {links.map((link) => <Link key={link.href} href={link.href} aria-current={pathname === link.href ? "page" : undefined}>{link.label}</Link>)}
      </nav>
      <main id="staff-main" className="staff-main">{children}</main>
    </div>
    <footer className="staff-footer">Restricted operational workspace · Synthetic demonstration records</footer>
  </div>;
}
