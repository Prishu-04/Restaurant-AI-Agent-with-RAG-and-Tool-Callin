import Image from "next/image";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { brand } from "@/lib/brand";

const capabilities = [
  { number: "01", title: "Grounded answers", text: "The prototype can answer selected questions from supplied demo information and show its supporting sources." },
  { number: "02", title: "Structured lookups", text: "The backend has typed demo tools for menu, order and reservation lookups. They are not connected to this public website." },
  { number: "03", title: "Careful actions", text: "Reservation examples use a proposal and explicit confirmation flow in the demo UI. No booking is offered here." },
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
          <p className="demo-notice"><strong>Demo only.</strong> {brand.notice} Nothing on this website places an order or reservation.</p>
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
          <div><p className="eyebrow">A menu page, ready for real contracts</p><h2 id="menu-heading">Menu information</h2></div>
          <Link className="text-link" href="/menu">See menu availability <span aria-hidden="true">→</span></Link>
        </div>
        <Card className="menu-status-card"><CardContent>
          <Badge tone="terracotta">Live menu unavailable</Badge>
          <h3>No public menu feed is connected yet.</h3>
          <p>We are not showing sample dishes, prices or dietary details as if they were current restaurant information.</p>
          <Link className="button-link button-secondary" href="/menu">Read the menu status</Link>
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
        <div><p className="eyebrow">Reservations</p><h2 id="reservation-heading">Planning a visit?</h2><p>This demonstration does not check availability or accept bookings. Reservation workflows are available only in the separate synthetic-data demo environment.</p></div>
        <Link className="button-link button-light" href="/about">Understand the prototype</Link>
      </section>
      <p className="image-attribution">Hero photograph source: <a href="https://images.unsplash.com/photo-1414235077428-338989a2e8c0" target="_blank" rel="noreferrer">Unsplash image CDN</a>. Used under the Unsplash License; stored locally for this demo.</p>
    </div>
  );
}
