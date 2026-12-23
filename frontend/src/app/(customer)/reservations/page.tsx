import type { Metadata } from "next";
import { ReservationWorkflow } from "@/components/reservations/reservation-workflow";

export const metadata: Metadata = {
  title: "Demo reservations",
  description: "Check synthetic availability, review a backend proposal and explicitly confirm or reject it.",
  robots: { index: false, follow: false },
};

export default function ReservationsPage() {
  return <ReservationWorkflow />;
}
