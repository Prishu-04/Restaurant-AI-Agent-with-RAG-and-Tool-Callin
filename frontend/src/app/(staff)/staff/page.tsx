import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

export default function StaffFoundationPage() {
  return (
    <Card>
      <CardContent>
        <Badge tone="terracotta">Protected workspace placeholder</Badge>
        <h1 className="staff-title">Staff workspace foundation</h1>
        <p className="staff-copy">
          Staff authentication, permissions and operational APIs are not available in the backend yet.
          No staff records or actions are displayed here.
        </p>
      </CardContent>
    </Card>
  );
}
