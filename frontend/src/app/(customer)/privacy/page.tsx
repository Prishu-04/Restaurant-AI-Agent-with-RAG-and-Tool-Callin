import type { Metadata } from "next";
import { Badge } from "@/components/ui/badge";
import { brand } from "@/lib/brand";

export const metadata: Metadata = {
  title: "Privacy",
  description: "Data handling and privacy information for the restaurant assistant demonstration website.",
};

export default function PrivacyPage() {
  return <article className="content-page privacy-page">
    <Badge tone="olive">Privacy information</Badge>
    <h1>What this demonstration does with data.</h1>
    <p className="content-lede">This page describes the current website implementation, not a future service.</p>
    <section><h2>This website</h2><p>The public pages are static presentation pages. They contain no sign-in, chat input, booking form, order lookup or contact form. The website code does not write visitor details to the application database or send page content to an AI provider.</p></section>
    <section><h2>Demo records and separate backend</h2><p>The repository backend stores synthetic fixture records for its separate Streamlit demonstration. That application sends requests to the FastAPI service using a configured demo session. This website does not connect to those endpoints or expose the shared demo credential.</p></section>
    <section><h2>Cookies, analytics and local storage</h2><p>This website does not intentionally set application cookies, use browser local storage, or include an analytics integration. Hosting infrastructure may process standard request and security logs; those practices depend on the host and are not controlled by this repository.</p></section>
    <section><h2>AI and sensitive information</h2><p>No AI conversation is collected through these pages. If you use the separate demo, responses may be inaccurate and the backend may store synthetic conversation history. Do not enter real personal, payment, health or allergy information into a demonstration.</p></section>
    <section><h2>Changes and questions</h2><p>If a future version adds forms, accounts, analytics or AI interactions, this notice must be updated to describe the actual data, purpose, retention and service providers before those features are enabled.</p></section>
    <p className="privacy-demo-note">{brand.notice}</p>
  </article>;
}
