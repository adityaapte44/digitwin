"use client";

import { useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import type { TwinObject } from "@/lib/types";
import { SelectionOutline } from "./SelectionOutline";

interface RobotModelProps {
  twin: TwinObject;
  selected: boolean;
  onSelect: () => void;
}

// Warehouse pose {x, y, z, yaw} maps onto the R3F scene as
// position = (x, z, y) — x/y are the floor plane, z is height — and
// yaw becomes rotation about the vertical (Three's Y) axis.
export function RobotModel({ twin, selected, onSelect }: RobotModelProps) {
  const groupRef = useRef<THREE.Group>(null);
  const targetPos = useRef(new THREE.Vector3(twin.pose.x, twin.pose.z, twin.pose.y));
  const targetYaw = useRef(twin.pose.yaw);

  targetPos.current.set(twin.pose.x, twin.pose.z, twin.pose.y);
  targetYaw.current = twin.pose.yaw;

  useFrame((_, delta) => {
    const group = groupRef.current;
    if (!group) return;
    const lerpFactor = Math.min(1, delta * 6);
    group.position.lerp(targetPos.current, lerpFactor);

    const currentYaw = group.rotation.y;
    const diff = Math.atan2(Math.sin(targetYaw.current - currentYaw), Math.cos(targetYaw.current - currentYaw));
    group.rotation.y = currentYaw + diff * lerpFactor;
  });

  const healthColor = twin.health_score > 70 ? "#34d399" : twin.health_score > 40 ? "#f59e0b" : "#f87171";

  return (
    <group ref={groupRef} position={[twin.pose.x, twin.pose.z, twin.pose.y]}>
      <mesh
        castShadow
        onClick={(event) => {
          event.stopPropagation();
          onSelect();
        }}
      >
        <boxGeometry args={[0.8, 0.4, 1.2]} />
        <meshStandardMaterial color="#1a1d23" />
        <SelectionOutline selected={selected} />
      </mesh>
      <mesh position={[0, 0.42, 0]}>
        <sphereGeometry args={[0.08, 12, 12]} />
        <meshBasicMaterial color={healthColor} />
      </mesh>
    </group>
  );
}
