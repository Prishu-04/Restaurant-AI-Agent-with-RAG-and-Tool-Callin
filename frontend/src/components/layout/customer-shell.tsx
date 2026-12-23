"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { brand } from "@/lib/brand";

const links = [
  { href: "/", label: "Home" },
  { href: "/menu", label: "Menu" },
  { href: "/orders", label: "Orders" },
  { href: "/reservations", label: "Reservations" },
  { href: "/assistant", label: "Assistant" },
  { href: "/about", label: "About" },
];

function NavigationLinks({ onNavigate, pathname }: { onNavigate?: () => void; pathname: string }) {
  return links.map(({ href, label }) => (
    <Link
      key={href}
      href={href}
      onClick={onNavigate}
      aria-current={pathname === href ? "page" : undefined}
      className="nav-link"
    >
      {label}
    </Link>
  ));
}

export function CustomerShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);
  const currentLabel = links.find((link) => link.href === pathname)?.label;

  return (
    <div className="min-h-screen">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="site-header">
        <div className="site-header-inner">
          <Link href="/" className="brand-lockup" aria-label={`${brand.name} home`}>
            <span className="brand-mark" aria-hidden="true">{brand.mark}</span>
            <span className="brand-name">{brand.name}</span>
          </Link>
          <nav className="desktop-navigation" aria-label="Main navigation">
            <NavigationLinks pathname={pathname} />
          </nav>
           <button
             className="mobile-menu-toggle"
             type="button"
             aria-expanded={menuOpen}
             aria-controls="mobile-navigation"
             aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <span className="menu-icon" aria-hidden="true">{menuOpen ? "×" : "☰"}</span>
            <span>{menuOpen ? "Close" : "Menu"}</span>
          </button>
        </div>
        {menuOpen && (
          <nav id="mobile-navigation" className="mobile-navigation" aria-label="Mobile navigation">
            <NavigationLinks pathname={pathname} onNavigate={() => setMenuOpen(false)} />
            <Link className="mobile-privacy-link" href="/privacy" onClick={() => setMenuOpen(false)}>Privacy</Link>
          </nav>
        )}
      </header>
      {currentLabel && currentLabel !== "Home" && (
        <div className="breadcrumb-wrap">
          <nav className="breadcrumb" aria-label="Breadcrumb">
            <Link href="/">Home</Link><span aria-hidden="true">/</span><span aria-current="page">{currentLabel}</span>
          </nav>
        </div>
      )}
      <main id="main-content">{children}</main>
      <footer className="site-footer">
        <div className="footer-inner">
          <div className="footer-brand">
            <span className="brand-mark" aria-hidden="true">{brand.mark}</span>
            <div><strong>{brand.name}</strong><p>{brand.descriptor}</p></div>
          </div>
          <p className="footer-notice">{brand.notice} Any displayed menu, order, reservation and handoff data comes from synthetic demo records.</p>
          <nav className="footer-links" aria-label="Footer navigation">
            <Link href="/menu">Menu</Link><Link href="/orders">Orders</Link><Link href="/reservations">Reservations</Link><Link href="/about">About this demo</Link><Link href="/privacy">Privacy</Link><Link href="/staff/sign-in">Staff sign in</Link>
          </nav>
          <p className="footer-copyright">Demonstration interface · Synthetic data only</p>
        </div>
      </footer>
    </div>
  );
}
