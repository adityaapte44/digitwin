import { create } from "zustand";
import type { Alert, LiveEvent, Pose, TwinObject } from "@/lib/types";

interface TwinStoreState {
  twinObjects: Record<string, TwinObject>;
  latestReadings: Record<string, Record<string, number>>; // twin_object_id -> sensor_type -> value
  trails: Record<string, Pose[]>; // twin_object_id -> last N poses, for TrajectoryTrail
  alerts: Alert[];

  setInitialTwins: (twins: TwinObject[]) => void;
  setInitialAlerts: (alerts: Alert[]) => void;
  applyEvent: (event: LiveEvent) => void;
}

const MAX_TRAIL_LENGTH = 40;

export const useTwinStore = create<TwinStoreState>((set, get) => ({
  twinObjects: {},
  latestReadings: {},
  trails: {},
  alerts: [],

  setInitialTwins: (twins) =>
    set({
      twinObjects: Object.fromEntries(twins.map((t) => [t.id, t])),
    }),

  setInitialAlerts: (alerts) => set({ alerts }),

  applyEvent: (event) => {
    if (event.type === "pose_update") {
      const existing = get().twinObjects[event.twin_object_id];
      if (!existing) return;
      const updated: TwinObject = { ...existing, pose: event.pose };
      const trail = get().trails[event.twin_object_id] ?? [];
      const nextTrail = [...trail, event.pose].slice(-MAX_TRAIL_LENGTH);
      set((state) => ({
        twinObjects: { ...state.twinObjects, [event.twin_object_id]: updated },
        trails: { ...state.trails, [event.twin_object_id]: nextTrail },
      }));
    } else if (event.type === "sensor_update") {
      set((state) => {
        const next = { ...state.latestReadings };
        for (const reading of event.readings) {
          next[reading.twin_object_id] = {
            ...next[reading.twin_object_id],
            [reading.sensor_type]: reading.value,
          };
        }
        return { latestReadings: next };
      });
    } else if (event.type === "health_update") {
      const existing = get().twinObjects[event.twin_object_id];
      if (!existing) return;
      set((state) => ({
        twinObjects: {
          ...state.twinObjects,
          [event.twin_object_id]: {
            ...existing,
            health_score: event.health_score,
            risk_score: event.risk_score,
          },
        },
      }));
    } else if (event.type === "alert") {
      set((state) => ({ alerts: [event.alert, ...state.alerts] }));
    }
  },
}));
