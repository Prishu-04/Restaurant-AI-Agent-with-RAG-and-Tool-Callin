import type { HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

type BadgeTone = "neutral" | "olive" | "terracotta";

export function Badge({ className, tone = "neutral", ...props }: HTMLAttributes<HTMLSpanElement> & { tone?: BadgeTone }) {
  const toneClass = {
    neutral: "border-[var(--color-border-strong)] bg-[var(--color-parchment)] text-[var(--color-espresso)]",
    olive: "border-[#89917e] bg-[#eef0e9] text-[#394330]",
    terracotta: "border-[#d7a08b] bg-[#f8e9e2] text-[#713722]",
  }[tone];

  return <span className={cn("inline-flex items-center rounded-full border px-3 py-1 text-xs font-semibold", toneClass, className)} {...props} />;
}
