import Link from "next/link";
import { brand } from "@/lib/brand";

export function CustomerShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="site-header">
        <div className="site-header-inner">
          <Link href="/" className="brand-lockup" aria-label={`${brand.name} home`}>
            <span className="brand-mark" aria-hidden="true">{brand.mark}</span>
            <span className="brand-name">{brand.name}</span>
          </Link>
          <span className="header-note">Customer experience foundation</span>
        </div>
      </header>
      <main id="main-content">{children}</main>
      <footer className="site-footer">
        <p>{brand.notice}</p>
      </footer>
    </div>
  );
}
