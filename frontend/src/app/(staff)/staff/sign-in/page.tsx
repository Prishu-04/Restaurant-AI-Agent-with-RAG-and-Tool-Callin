import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { StaffSignInForm } from "@/components/staff/staff-sign-in-form";

export default async function StaffSignInPage({ searchParams }: { searchParams: Promise<{ expired?: string }> }) {
  const { expired } = await searchParams;
  return (
    <Card>
      <CardContent>
        <Badge tone="olive">Authorized staff only</Badge>
        <h1 className="staff-title">Staff access</h1>
        <p className="staff-copy">Sign in with your individually provisioned staff account. Access is checked by the FastAPI service on every request.</p>
        {expired && <p className="staff-error" role="status">Your staff session expired. Sign in again.</p>}
        <StaffSignInForm expired={Boolean(expired)} />
      </CardContent>
    </Card>
  );
}
