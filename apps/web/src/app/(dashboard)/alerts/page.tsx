"use client";

import { useMemo, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { PanelHeader } from "@/components/dashboard/PanelHeader";
import { api } from "@/lib/api-client";
import type { AlertSeverity, AlertStatus } from "@/lib/types";
import { useTwinStore } from "@/store/twin-store";

const SEVERITY_VARIANT: Record<AlertSeverity, "info" | "warning" | "danger"> = {
  info: "info",
  warning: "warning",
  critical: "danger",
};

const STATUS_FILTERS: (AlertStatus | "all")[] = ["all", "open", "ack", "resolved"];

export default function AlertsPage() {
  const alerts = useTwinStore((s) => s.alerts);
  const twinObjects = useTwinStore((s) => s.twinObjects);
  const [filter, setFilter] = useState<AlertStatus | "all">("all");
  const queryClient = useQueryClient();

  const updateMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: AlertStatus }) => api.updateAlertStatus(id, status),
    onSuccess: () => {
      toast.success("Alert updated");
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
    },
  });

  const filtered = useMemo(
    () => (filter === "all" ? alerts : alerts.filter((a) => a.status === filter)),
    [alerts, filter]
  );

  return (
    <Card>
      <PanelHeader
        title="Alerts"
        action={
          <div className="flex gap-1">
            {STATUS_FILTERS.map((status) => (
              <Button key={status} size="sm" variant={filter === status ? "default" : "outline"} onClick={() => setFilter(status)}>
                {status}
              </Button>
            ))}
          </div>
        }
      />
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Severity</TableHead>
            <TableHead>Twin Object</TableHead>
            <TableHead>Title</TableHead>
            <TableHead>Explanation</TableHead>
            <TableHead>Status</TableHead>
            <TableHead>Time</TableHead>
            <TableHead />
          </TableRow>
        </TableHeader>
        <TableBody>
          {filtered.map((alert) => (
            <TableRow key={alert.id}>
              <TableCell>
                <Badge variant={SEVERITY_VARIANT[alert.severity]}>{alert.severity}</Badge>
              </TableCell>
              <TableCell className="text-sm">{twinObjects[alert.twin_object_id]?.name ?? alert.twin_object_id.slice(0, 8)}</TableCell>
              <TableCell className="text-sm">{alert.title}</TableCell>
              <TableCell className="max-w-xs truncate text-xs text-muted" title={alert.ai_explanation ?? ""}>
                {alert.ai_explanation ?? "—"}
              </TableCell>
              <TableCell className="text-xs capitalize">{alert.status}</TableCell>
              <TableCell className="telemetry text-xs text-muted">{new Date(alert.created_at).toLocaleTimeString()}</TableCell>
              <TableCell>
                {alert.status !== "resolved" && (
                  <Button size="sm" variant="outline" onClick={() => updateMutation.mutate({ id: alert.id, status: "resolved" })}>
                    Resolve
                  </Button>
                )}
              </TableCell>
            </TableRow>
          ))}
          {filtered.length === 0 && (
            <TableRow>
              <TableCell colSpan={7} className="py-8 text-center text-sm text-muted">
                No alerts.
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </Card>
  );
}
