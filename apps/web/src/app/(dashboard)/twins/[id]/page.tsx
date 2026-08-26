"use client";

import { use, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { PanelHeader } from "@/components/dashboard/PanelHeader";
import { StatTile } from "@/components/dashboard/StatTile";
import { AiAskPanel } from "@/components/dashboard/AiAskPanel";
import { BoundingBoxOverlay } from "@/components/twin-scene/BoundingBoxOverlay";
import { api } from "@/lib/api-client";
import { useProject } from "@/hooks/useProject";
import { useTwinStore } from "@/store/twin-store";

interface AnalyzeFrameResult {
  boxes: { label: string; confidence: number; x: number; y: number; width: number; height: number }[];
  mode: string;
}

export default function TwinDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { project } = useProject();
  const twin = useTwinStore((s) => s.twinObjects[id]);
  const readings = useTwinStore((s) => s.latestReadings[id]) ?? {};

  const twinQuery = useQuery({ queryKey: ["twin", id], queryFn: () => api.getTwin(id), enabled: !twin });
  const resolved = twin ?? twinQuery.data;

  const [analysis, setAnalysis] = useState<AnalyzeFrameResult | null>(null);
  const analyzeMutation = useMutation({
    mutationFn: async () => {
      const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/api/v1/cv/analyze-frame`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ twin_object_id: id }),
      });
      return (await res.json()) as AnalyzeFrameResult;
    },
    onSuccess: setAnalysis,
  });

  if (!resolved || !project) {
    return <div className="flex h-full items-center justify-center text-muted">Loading twin object...</div>;
  }

  const healthTone = resolved.health_score > 70 ? "success" : resolved.health_score > 40 ? "warning" : "danger";

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold">{resolved.name}</h1>
          <p className="text-sm text-muted">{resolved.type}</p>
        </div>
        <Badge variant={healthTone === "success" ? "success" : healthTone === "warning" ? "warning" : "danger"}>
          health {resolved.health_score.toFixed(0)}
        </Badge>
      </div>

      <div className="grid grid-cols-4 gap-4">
        <StatTile label="Health" value={resolved.health_score.toFixed(0)} tone={healthTone} />
        <StatTile label="Risk" value={resolved.risk_score.toFixed(0)} tone={resolved.risk_score > 50 ? "warning" : "default"} />
        <StatTile label="Battery" value={(readings.battery ?? 0).toFixed(1)} unit="%" />
        <StatTile label="Motor Current" value={(readings.motor_current ?? 0).toFixed(1)} unit="A" />
      </div>

      <Card>
        <Tabs defaultValue="vision">
          <div className="px-4 pt-4">
            <TabsList>
              <TabsTrigger value="vision">Vision</TabsTrigger>
              <TabsTrigger value="maintenance">Maintenance</TabsTrigger>
              <TabsTrigger value="ask">Ask AI</TabsTrigger>
            </TabsList>
          </div>

          <TabsContent value="vision" className="px-4 pb-4">
            <div className="relative aspect-video overflow-hidden rounded-[6px] border border-panel-border bg-background">
              <div className="flex h-full items-center justify-center text-xs text-muted">
                camera feed placeholder — no live video in this slice
              </div>
              {analysis && <BoundingBoxOverlay boxes={analysis.boxes} />}
            </div>
            <div className="mt-3 flex items-center gap-3">
              <Button size="sm" onClick={() => analyzeMutation.mutate()} disabled={analyzeMutation.isPending}>
                Analyze Frame
              </Button>
              {analysis && <Badge variant="info">{analysis.mode}</Badge>}
            </div>
          </TabsContent>

          <TabsContent value="maintenance" className="px-4 pb-4">
            <p className="text-sm text-muted">No maintenance events recorded yet.</p>
          </TabsContent>

          <TabsContent value="ask" className="px-4 pb-4">
            <AiAskPanel projectId={project.id} twinObjectId={resolved.id} />
          </TabsContent>
        </Tabs>
      </Card>

      <Card>
        <PanelHeader title="Sensor Links" />
        <CardContent className="flex flex-wrap gap-2">
          {Object.entries(readings).length === 0 && <span className="text-sm text-muted">No live readings yet.</span>}
          {Object.entries(readings).map(([sensorType, value]) => (
            <Badge key={sensorType} variant="default">
              {sensorType}: {value.toFixed(2)}
            </Badge>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
