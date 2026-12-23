"use client";

export default function GlobalError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <html lang="en">
      <body>
        <main className="boundary-page">
          <p className="eyebrow">Something went wrong</p>
          <h1>We could not load this view.</h1>
          <button className="boundary-retry" onClick={() => reset()}>Try again</button>
        </main>
      </body>
    </html>
  );
}
