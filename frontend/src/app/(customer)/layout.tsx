import { CustomerShell } from "@/components/layout/customer-shell";

export default function CustomerLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <CustomerShell>{children}</CustomerShell>;
}
