import type { Metadata } from "next";

export const metadata: Metadata = {
  robots: { index: false, follow: false },
};

export default function StaffLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <div className="staff-entry"><main className="staff-placeholder"><div className="staff-placeholder-inner">{children}</div></main></div>
  );
}
