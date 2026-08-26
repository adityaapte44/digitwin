"use client";

import { Suspense } from "react";
import { Canvas } from "@react-three/fiber";
import { Grid, OrbitControls } from "@react-three/drei";
import type { Project, TwinObject } from "@/lib/types";
import { WarehouseFloor } from "./WarehouseFloor";
import { RobotModel } from "./RobotModel";
import { TrajectoryTrail } from "./TrajectoryTrail";
import { HeatmapOverlay } from "./HeatmapOverlay";

interface TwinSceneProps {
  project: Project;
  twinObjects: TwinObject[];
  selectedId: string | null;
  onSelect: (id: string | null) => void;
  showHeatmap?: boolean;
}

export function TwinScene({ project, twinObjects, selectedId, onSelect, showHeatmap = false }: TwinSceneProps) {
  const robots = twinObjects.filter((t) => t.type === "robot");

  return (
    <Canvas
      shadows
      camera={{ position: [0, 26, 30], fov: 45 }}
      onPointerMissed={() => onSelect(null)}
      className="rounded-[8px]"
    >
      <color attach="background" args={["#08090b"]} />
      <ambientLight intensity={0.55} />
      <directionalLight position={[20, 30, 10]} intensity={1.1} castShadow />

      <Suspense fallback={null}>
        <WarehouseFloor floorPlan={project.floor_plan_meta} />
        {showHeatmap && <HeatmapOverlay twinObjects={twinObjects} />}
        {robots.map((robot) => (
          <group key={robot.id}>
            <RobotModel twin={robot} selected={robot.id === selectedId} onSelect={() => onSelect(robot.id)} />
            <TrajectoryTrail twinObjectId={robot.id} />
          </group>
        ))}
      </Suspense>

      <Grid infiniteGrid fadeDistance={70} cellColor="#181b21" sectionColor="#22252b" />
      <OrbitControls makeDefault minDistance={8} maxDistance={90} maxPolarAngle={Math.PI / 2.1} />
    </Canvas>
  );
}
