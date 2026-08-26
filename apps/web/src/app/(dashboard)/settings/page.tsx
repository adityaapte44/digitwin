"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PanelHeader } from "@/components/dashboard/PanelHeader";
import { useProject } from "@/hooks/useProject";

// Stub: lists the org/project/members context only — no invite flow, no
// role editing UI yet. Real plan: full membership management backed by
// POST/PATCH/DELETE on /api/v1/projects/{id}/members (not built in this
// slice — see routers/auth.py's docstring for the auth mechanism this
// would sit on top of).
export default function SettingsPage() {
  const { project } = useProject();

  return (
    <div className="flex flex-col gap-4">
      <Card>
        <PanelHeader title="Project" />
        <CardContent className="flex flex-col gap-2 text-sm">
          <div className="flex justify-between">
            <span className="text-muted">Name</span>
            <span>{project?.name ?? "—"}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted">Domain</span>
            <span className="capitalize">{project?.domain ?? "—"}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted">Project ID</span>
            <span className="telemetry text-xs">{project?.id ?? "—"}</span>
          </div>
        </CardContent>
      </Card>

      <Card>
        <PanelHeader title="Members" />
        <CardContent className="flex items-center justify-between text-sm">
          <span>demo@digitwin.dev</span>
          <Badge variant="info">admin</Badge>
        </CardContent>
      </Card>
    </div>
  );
}
