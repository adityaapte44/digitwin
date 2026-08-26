"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { api } from "@/lib/api-client";
import type { Alert, AlertSeverity } from "@/lib/types";
import { useTwinStore } from "@/store/twin-store";

const SEVERITY_VARIANT: Record<AlertSeverity, "info" | "warning" | "danger"> = {
  info: "info",
  warning: "warning",
  critical: "danger",
};

export function AlertFeed({ limit }: { limit?: number }) {
  const alerts = useTwinStore((s) => s.alerts);
  const queryClient = useQueryClient();

  const resolveMutation = useMutation({
    mutationFn: (alertId: string) => api.updateAlertStatus(alertId, "resolved"),
    onSuccess: () => {
      toast.success("Alert resolved");
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
    },
  });

  const shown = limit ? alerts.slice(0, limit) : alerts;

  if (shown.length === 0) {
    return <div className="p-6 text-center text-sm text-muted">No alerts yet.</div>;
  }

  return (
    <ScrollArea className="h-full scrollbar-thin">
      <div className="flex flex-col divide-y divide-panel-border">
        {shown.map((alert: Alert) => (
          <div key={alert.id} className="flex flex-col gap-1.5 p-4">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge variant={SEVERITY_VARIANT[alert.severity]}>{alert.severity}</Badge>
                <span className="text-sm font-medium">{alert.title}</span>
              </div>
              {alert.status !== "resolved" && (
                <Button size="sm" variant="outline" onClick={() => resolveMutation.mutate(alert.id)}>
                  Resolve
                </Button>
              )}
            </div>
            {alert.ai_explanation && <p className="text-xs text-muted">{alert.ai_explanation}</p>}
            <span className="telemetry text-[10px] text-muted">{new Date(alert.created_at).toLocaleTimeString()}</span>
          </div>
        ))}
      </div>
    </ScrollArea>
  );
}
