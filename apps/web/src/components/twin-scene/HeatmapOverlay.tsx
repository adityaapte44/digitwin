import type { TwinObject } from "@/lib/types";

/**
 * One representative scalar-field overlay (risk density under each robot).
 * Temperature and segmentation overlays from the product spec follow the
 * same pattern — a colored plane/instance driven by a per-object scalar —
 * so they're not duplicated here.
 */
export function HeatmapOverlay({ twinObjects }: { twinObjects: TwinObject[] }) {
  return (
    <group>
      {twinObjects
        .filter((t) => t.type === "robot")
        .map((t) => {
          const intensity = Math.min(1, t.risk_score / 100);
          const r = Math.round(248 * intensity + 34 * (1 - intensity));
          const g = Math.round(113 * intensity + 211 * (1 - intensity));
          const color = `rgb(${r}, ${g}, 80)`;
          return (
            <mesh key={t.id} position={[t.pose.x, 0.02, t.pose.y]} rotation={[-Math.PI / 2, 0, 0]}>
              <circleGeometry args={[1.4 + intensity * 1.4, 24]} />
              <meshBasicMaterial color={color} transparent opacity={0.2 + intensity * 0.3} />
            </mesh>
          );
        })}
    </group>
  );
}
