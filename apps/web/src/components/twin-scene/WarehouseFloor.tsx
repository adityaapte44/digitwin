import type { Project } from "@/lib/types";

interface WarehouseFloorProps {
  floorPlan: Project["floor_plan_meta"];
}

export function WarehouseFloor({ floorPlan }: WarehouseFloorProps) {
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[floorPlan.width, floorPlan.depth]} />
        <meshStandardMaterial color="#0d0f13" />
      </mesh>

      {floorPlan.shelves.map((shelf, i) => (
        <mesh key={`shelf-${i}`} position={[shelf.x, 0.6, shelf.y]} castShadow>
          <boxGeometry args={[shelf.w, 1.2, shelf.d]} />
          <meshStandardMaterial color="#1c2027" />
        </mesh>
      ))}

      {floorPlan.conveyors.map((conv, i) => (
        <mesh key={`conveyor-${i}`} position={[conv.x, 0.25, conv.y]} castShadow>
          <boxGeometry args={[conv.w, 0.5, conv.d]} />
          <meshStandardMaterial color="#20242c" />
        </mesh>
      ))}

      <mesh position={[floorPlan.dock.x, 0.06, floorPlan.dock.y]}>
        <boxGeometry args={[floorPlan.dock.w, 0.08, floorPlan.dock.d]} />
        <meshStandardMaterial color="#22d3ee" transparent opacity={0.25} />
      </mesh>
    </group>
  );
}
