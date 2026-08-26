"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { Card, CardContent } from "@/components/ui/card";
import { PanelHeader } from "@/components/dashboard/PanelHeader";
import { StatTile } from "@/components/dashboard/StatTile";
import { AlertFeed } from "@/components/dashboard/AlertFeed";
import { TwinScene } from "@/components/twin-scene/TwinScene";
import { useProject } from "@/hooks/useProject";
import { useTwinStore } from "@/store/twin-store";

export default function DashboardPage() {
  const { project, isLoading } = useProject();
  const twinObjects = useTwinStore((s) => s.twinObjects);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const twinList = useMemo(() => Object.values(twinObjects), [twinObjects]);
  const robots = twinList.filter((t) => t.type === "robot");

  const avgHealth = robots.length ? robots.reduce((sum, r) => sum + r.health_score, 0) / robots.length : 100;
  const openRisk = robots.filter((r) => r.risk_score > 50).length;

  if (isLoading || !project) {
    return <div className="flex h-full items-center justify-center text-muted">Loading digital twin...</div>;
  }

  return (
    <div className="flex h-full flex-col gap-4">
      <div className="grid grid-cols-4 gap-4">
        <StatTile label="Fleet Health" value={avgHealth.toFixed(0)} unit="/ 100" tone={avgHealth > 70 ? "success" : avgHealth > 40 ? "warning" : "danger"} />
        <StatTile label="Robots Online" value={String(robots.length)} />
        <StatTile label="At-Risk Assets" value={String(openRisk)} tone={openRisk > 0 ? "warning" : "default"} />
        <StatTile label="Twin Objects" value={String(twinList.length)} />
      </div>

      <div className="grid flex-1 grid-cols-3 gap-4 overflow-hidden">
        <Card className="col-span-2 flex flex-col overflow-hidden">
          <PanelHeader title="Live Digital Twin" />
          <div className="flex-1">
            <TwinScene project={project} twinObjects={twinList} selectedId={selectedId} onSelect={setSelectedId} showHeatmap />
          </div>
          {selectedId && twinObjects[selectedId] && (
            <CardContent className="border-t border-panel-border">
              <Link href={`/twins/${selectedId}`} className="text-sm text-accent hover:underline">
                {twinObjects[selectedId].name} — view details →
              </Link>
            </CardContent>
          )}
        </Card>

        <Card className="flex flex-col overflow-hidden">
          <PanelHeader title="Recent Alerts" />
          <div className="flex-1 overflow-hidden">
            <AlertFeed limit={20} />
          </div>
        </Card>
      </div>
    </div>
  );
}
