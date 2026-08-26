"use client";

import { useMemo, useState } from "react";
import { useQueries } from "@tanstack/react-query";
import { Card } from "@/components/ui/card";
import { PanelHeader } from "@/components/dashboard/PanelHeader";
import { TwinScene } from "@/components/twin-scene/TwinScene";
import { api } from "@/lib/api-client";
import { useProject } from "@/hooks/useProject";
import { useTwinStore } from "@/store/twin-store";
import type { TwinObject } from "@/lib/types";

export default function ReplayPage() {
  const { project } = useProject();
  const twinObjects = useTwinStore((s) => s.twinObjects);
  const robots = useMemo(() => Object.values(twinObjects).filter((t) => t.type === "robot"), [twinObjects]);

  const timelineQueries = useQueries({
    queries: robots.map((r) => ({
      queryKey: ["timeline", r.id],
      queryFn: () => api.getTimeline(r.id),
      enabled: robots.length > 0,
    })),
  });

  const allLoaded = timelineQueries.length > 0 && timelineQueries.every((q) => q.data);
  const [scrub, setScrub] = useState(100); // percent through the loaded window

  const { start, end } = useMemo(() => {
    const allTs = timelineQueries.flatMap((q) => (q.data ?? []).map((p) => new Date(p.ts).getTime()));
    if (allTs.length === 0) {
      const now = Date.now();
      return { start: now - 3600_000, end: now };
    }
    return { start: Math.min(...allTs), end: Math.max(...allTs) };
  }, [timelineQueries]);

  const targetTs = start + ((end - start) * scrub) / 100;

  const historicalTwins: TwinObject[] = useMemo(
    () =>
      robots.map((robot, i) => {
        const points = timelineQueries[i]?.data ?? [];
        const point = [...points].reverse().find((p) => new Date(p.ts).getTime() <= targetTs) ?? points[0];
        return point ? { ...robot, pose: point.pose } : robot;
      }),
    [robots, timelineQueries, targetTs]
  );

  if (!project) {
    return <div className="flex h-full items-center justify-center text-muted">Loading digital twin...</div>;
  }

  return (
    <div className="flex h-full flex-col gap-4">
      <Card className="flex flex-1 flex-col overflow-hidden">
        <PanelHeader title="Historical Replay" />
        <div className="flex-1">
          <TwinScene project={project} twinObjects={historicalTwins} selectedId={null} onSelect={() => {}} />
        </div>
      </Card>

      <Card>
        <div className="flex items-center gap-4 p-4">
          <span className="telemetry text-xs text-muted">{new Date(start).toLocaleTimeString()}</span>
          <input
            type="range"
            min={0}
            max={100}
            value={scrub}
            onChange={(e) => setScrub(Number(e.target.value))}
            className="h-1 flex-1 accent-accent"
            disabled={!allLoaded}
          />
          <span className="telemetry text-xs text-muted">{new Date(end).toLocaleTimeString()}</span>
        </div>
        <div className="telemetry px-4 pb-4 text-center text-sm text-accent">{new Date(targetTs).toLocaleTimeString()}</div>
      </Card>
    </div>
  );
}
