import Link from "next/link";

export default function NotFound() {
  return (
    <main className="boundary-page">
      <p className="eyebrow">Page not found</p>
      <h1>This page is not part of the current foundation.</h1>
      <Link className="boundary-link" href="/">Return to the foundation page</Link>
    </main>
  );
}
