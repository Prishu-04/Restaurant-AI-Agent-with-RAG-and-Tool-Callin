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
    <section><h2>Assistant messages</h2><p>The assistant page sends the message you enter to the FastAPI service through a same-origin server route. The backend stores user and assistant turns in its configured demo session history. That session is shared by visitors to this prototype; do not enter personal, order, reservation, payment, health or allergy information.</p></section>
    <section><h2>Demo records and AI processing</h2><p>The backend stores synthetic fixture records for its demonstrations. Assistant requests are processed by the backend’s configured model provider, which may be Gemini or a locally hosted Ollama service. The website does not call a model provider directly. Provider data handling depends on the operator’s backend configuration.</p></section>
    <section><h2>Cookies, analytics and local storage</h2><p>This website does not intentionally set application cookies, use browser local storage, or include an analytics integration. Hosting infrastructure may process standard request and security logs; those practices depend on the host and are not controlled by this repository.</p></section>
    <section><h2>AI and sensitive information</h2><p>Responses may be inaccurate. Citations show source metadata returned by the backend and do not guarantee that a response is correct. Do not rely on generated text for allergy or medical decisions, and do not enter real personal, payment, health or allergy information into this demonstration.</p></section>
    <section><h2>Changes and questions</h2><p>If a future version adds forms, accounts, analytics or AI interactions, this notice must be updated to describe the actual data, purpose, retention and service providers before those features are enabled.</p></section>
    <p className="privacy-demo-note">{brand.notice}</p>
  </article>;
}
