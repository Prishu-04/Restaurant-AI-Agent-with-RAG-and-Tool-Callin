import type { Metadata } from "next";
import { Badge } from "@/components/ui/badge";
import { brand } from "@/lib/brand";

export const metadata: Metadata = {
  title: "Privacy",
  description: "Data handling and privacy information for the restaurant assistant demonstration website.",
  alternates: { canonical: "/privacy" },
};

export default function PrivacyPage() {
  return <article className="content-page privacy-page">
    <Badge tone="olive">Privacy information</Badge>
    <h1>What this demonstration does with data.</h1>
    <p className="content-lede">This page describes the current website implementation, not a future service.</p>
    <section><h2>Requests and shared demo session</h2><p>Assistant messages, order lookups, reservation proposals and handoff requests are sent to FastAPI through same-origin server routes. Protected operations use one server-configured demo bearer and session. The session is shared by visitors, so assistant history and synthetic records are not private per visitor. Menu browsing uses a public read-only menu endpoint.</p></section>
    <section><h2>What the backend stores</h2><p>The backend stores assistant turns, pending actions, confirmed synthetic reservation changes, human handoff tickets and audit events. Order and reservation lookups are checked against the customer attached to the configured demo session. All seeded restaurant and customer records are synthetic. Do not enter personal, payment, health or allergy information.</p></section>
    <section><h2>AI processing</h2><p>Assistant requests are processed by the backend’s configured model provider, which may be Gemini or a locally hosted Ollama service. The website does not call a model provider directly. Provider data handling depends on the operator’s backend configuration.</p></section>
    <section><h2>Cookies, analytics and local storage</h2><p>The public customer flows use server-configured demo credentials and do not set a browser application cookie. Staff sign-in sets HttpOnly, SameSite Strict session and CSRF cookies, which the browser cannot read through JavaScript. The website does not use browser local storage or include an analytics integration. Hosting infrastructure may process standard request and security logs; those practices depend on the host and are not controlled by this repository.</p></section>
    <section><h2>AI and sensitive information</h2><p>Responses may be inaccurate. Citations show source metadata returned by the backend and do not guarantee that a response is correct. Do not rely on generated text for allergy or medical decisions, and do not enter real personal, payment, health or allergy information into this demonstration.</p></section>
    <section><h2>Changes and questions</h2><p>If a future version adds forms, accounts, analytics or AI interactions, this notice must be updated to describe the actual data, purpose, retention and service providers before those features are enabled.</p></section>
    <p className="privacy-demo-note">{brand.notice}</p>
  </article>;
}
