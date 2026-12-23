"use client";

export default function MenuError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return <section className="content-page menu-page" aria-labelledby="menu-error-title">
    <p className="eyebrow">Menu information</p>
    <h1 id="menu-error-title">We could not load this view.</h1>
    <p className="content-lede">No verified public menu service is connected. Please try again later.</p>
    <button className="boundary-retry" onClick={() => reset()}>Try again</button>
  </section>;
}
