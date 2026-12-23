import type { Metadata } from "next";
import { HandoffForm } from "@/components/assistant/handoff-form";
import { AssistantChat } from "@/components/assistant/assistant-chat";

export const metadata: Metadata = {
  title: "Assistant demo",
  description: "Ask the synthetic-data restaurant assistant and review backend-provided citations and statuses.",
  robots: { index: false, follow: false },
};

export default function AssistantPage() {
  return <><AssistantChat /><div className="content-page"><HandoffForm /></div></>;
}
