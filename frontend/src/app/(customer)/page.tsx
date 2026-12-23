import Image from "next/image";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { brand } from "@/lib/brand";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Restaurant assistant demo",
  description: "Explore a synthetic restaurant assistant prototype with grounded information and carefully bounded demo operations.",
  alternates: { canonical: "/" },
};

const capabilities = [
  { number: "01", title: "Grounded answers", text: "The prototype can answer selected questions from supplied demo information and show its supporting sources." },
  { number: "02", title: "Structured lookups", text: "Menu, order and reservation facts are read from typed FastAPI contracts and synthetic records." },
  { number: "03", title: "Careful actions", text: "Reservation proposals stay separate from confirmation. The backend performs each demo write only after explicit approval." },
];

export default function HomePage() {
  return (
    <div>
      <section className="landing-hero" aria-labelledby="welcome-heading">
        <div className="landing-hero-copy">
          <Badge tone="olive">A restaurant assistant prototype</Badge>
          <p className="eyebrow">A clearer way to explore what an assistant can do</p>
          <h1 id="welcome-heading">Hospitality, thoughtfully <em>reimagined.</em></h1>
          <p className="hero-description">A portfolio demonstration of a restaurant assistant grounded in synthetic information, structured tools and clear human confirmation.</p>
          <div className="hero-actions">
            <Link className="button-link button-primary" href="/menu">Explore menu status</Link>
            <Link className="text-link" href="/assistant">Ask the demo assistant <span aria-hidden="true">→</span></Link>
          </div>
          <p className="demo-notice"><strong>Demo only.</strong> {brand.notice} Website actions affect synthetic demo records only.</p>
        </div>
        <figure className="hero-image-wrap">
          <Image
            className="hero-image"
            src="/images/restaurant-table.jpg"
            alt="An elegantly set restaurant table with plates, glassware and warm ambient lighting"
            width={1800}
            height={1200}
            preload
            sizes="(max-width: 760px) 100vw, (max-width: 1100px) 48vw, 44vw"
          />
          <figcaption>Atmosphere image · illustrative, not a real venue</figcaption>
          <span className="image-accent" aria-hidden="true">Warmth<br />in every detail</span>
        </figure>
      </section>

      <section className="section menu-preview" aria-labelledby="menu-heading">
        <div className="section-heading-row">
          <div><p className="eyebrow">Returned by the FastAPI demo API</p><h2 id="menu-heading">Menu information</h2></div>
          <Link className="text-link" href="/menu">See menu availability <span aria-hidden="true">→</span></Link>
        </div>
        <Card className="menu-status-card"><CardContent>
          <Badge tone="olive">Synthetic menu catalogue</Badge>
          <h3>Browse backend-returned demo menu details.</h3>
          <p>Items and prices are synthetic and do not represent a live restaurant menu.</p>
          <Link className="button-link button-secondary" href="/menu">Browse the demo menu</Link>
        </CardContent></Card>
      </section>

      <section className="section capability-section" aria-labelledby="capability-heading">
        <p className="eyebrow">Designed for useful, bounded assistance</p>
        <h2 id="capability-heading">A helpful answer starts with honest limits.</h2>
        <div className="capability-grid">
          {capabilities.map((capability) => <article className="capability-card" key={capability.number}>
            <span className="capability-number">{capability.number}</span><h3>{capability.title}</h3><p>{capability.text}</p>
          </article>)}
        </div>
      </section>

      <section className="reservation-callout" aria-labelledby="reservation-heading">
        <div><p className="eyebrow">Synthetic reservation workflow</p><h2 id="reservation-heading">Review a demo proposal.</h2><p>Check availability and review the exact proposed details. A synthetic reservation is created only after you explicitly confirm the backend proposal.</p></div>
        <Link className="button-link button-light" href="/reservations">Open reservations</Link>
      </section>
      <p className="image-attribution">Hero photograph source: <a href="https://images.unsplash.com/photo-1414235077428-338989a2e8c0" target="_blank" rel="noreferrer">Unsplash image CDN</a>. Used under the Unsplash License; stored locally for this demo.</p>
    </div>
  );
}
