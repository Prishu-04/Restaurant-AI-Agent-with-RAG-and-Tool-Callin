import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { brand } from "@/lib/brand";

export default function HomePage() {
  return (
    <div className="foundation-page">
      <section className="foundation-hero" aria-labelledby="welcome-heading">
        <div className="hero-copy">
          <Badge tone="olive">Website foundation</Badge>
          <p className="eyebrow">Warm hospitality, thoughtful technology</p>
          <h1 id="welcome-heading">A considered welcome for <em>{brand.name}</em>.</h1>
          <p className="hero-description">
            This is the design-system starting point for a synthetic restaurant assistant demo.
            Customer journeys will connect to verified backend contracts in later phases.
          </p>
          <Button type="button" size="large" disabled aria-describedby="journey-note">Customer journeys are not connected yet</Button>
          <p className="journey-note" id="journey-note">No live menu, booking or order service is represented here.</p>
          <p className="demo-notice">{brand.notice}</p>
        </div>
        <Card className="foundation-card">
          <CardContent>
            <span className="card-kicker">A clear foundation</span>
            <h2>One design language</h2>
            <p>Cream and parchment surfaces, espresso typography and restrained terracotta and olive accents.</p>
            <div className="token-swatches" aria-label="Warm Premium palette">
              <span className="swatch swatch-cream"><span>Cream</span></span>
              <span className="swatch swatch-terracotta"><span>Terracotta</span></span>
              <span className="swatch swatch-olive"><span>Olive</span></span>
            </div>
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
