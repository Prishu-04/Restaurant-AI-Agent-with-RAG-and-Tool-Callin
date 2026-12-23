import type { Metadata } from "next";

export const metadata: Metadata = {
  robots: { index: false, follow: false },
};

export default function StaffLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <div className="staff-entry">
      <a className="staff-skip-link" href="#staff-sign-in-content">Skip to staff sign in</a>
      <main id="staff-sign-in-content" className="staff-placeholder"><div className="staff-placeholder-inner">{children}</div></main>
    </div>
  );
}
