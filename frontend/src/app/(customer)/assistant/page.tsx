import type { Metadata } from "next";
import { AssistantChat } from "@/components/assistant/assistant-chat";

export const metadata: Metadata = {
  title: "Assistant demo",
  description: "Ask the synthetic-data restaurant assistant and review backend-provided citations and statuses.",
};

export default function AssistantPage() {
  return <AssistantChat />;
}
