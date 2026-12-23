import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

export default function StaffSignInPlaceholder() {
  return (
    <Card>
      <CardContent>
        <Badge tone="terracotta">Sign-in unavailable</Badge>
        <h1 className="staff-title">Staff access</h1>
        <p className="staff-copy">
          The backend does not yet provide staff authentication. This placeholder does not accept
          credentials or create a staff session.
        </p>
      </CardContent>
    </Card>
  );
}
