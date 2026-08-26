"use client";

import { Line } from "@react-three/drei";
import { useTwinStore } from "@/store/twin-store";

export function TrajectoryTrail({ twinObjectId }: { twinObjectId: string }) {
  const trail = useTwinStore((s) => s.trails[twinObjectId]);
  if (!trail || trail.length < 2) return null;

  const points: [number, number, number][] = trail.map((p) => [p.x, p.z + 0.02, p.y]);
  return <Line points={points} color="#22d3ee" lineWidth={1} transparent opacity={0.45} />;
}
