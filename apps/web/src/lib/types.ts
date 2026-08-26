export type TwinObjectType = "robot" | "shelf" | "conveyor" | "forklift" | "dock";
export type SensorType =
  | "camera"
  | "lidar"
  | "encoder"
  | "battery"
  | "motor_current"
  | "temperature"
  | "imu"
  | "gps";
export type AlertSeverity = "info" | "warning" | "critical";
export type AlertStatus = "open" | "ack" | "resolved";

export interface Pose {
  x: number;
  y: number;
  z: number;
  yaw: number;
}

export interface Project {
  id: string;
  org_id: string;
  name: string;
  domain: string;
  floor_plan_meta: {
    width: number;
    depth: number;
    shelves: { x: number; y: number; w: number; d: number }[];
    conveyors: { x: number; y: number; w: number; d: number }[];
    dock: { x: number; y: number; w: number; d: number };
  };
  created_at: string;
}

export interface TwinObject {
  id: string;
  project_id: string;
  type: TwinObjectType;
  name: string;
  pose: Pose;
  state: Record<string, unknown>;
  health_score: number;
  risk_score: number;
  created_at: string;
  updated_at: string;
}

export interface Alert {
  id: string;
  project_id: string;
  twin_object_id: string;
  severity: AlertSeverity;
  category: string;
  title: string;
  description: string;
  ai_explanation: string | null;
  status: AlertStatus;
  created_at: string;
  resolved_at: string | null;
}

export interface TimelinePoint {
  ts: string;
  pose: Pose;
}

export interface AskResponse {
  answer: string;
  mode: "mock" | "openai";
  sources: string[];
}

export type LiveEvent =
  | { type: "pose_update"; twin_object_id: string; pose: Pose }
  | { type: "sensor_update"; readings: { twin_object_id: string; sensor_type: SensorType; value: number }[] }
  | { type: "health_update"; twin_object_id: string; health_score: number; risk_score: number }
  | { type: "alert"; alert: Alert };
