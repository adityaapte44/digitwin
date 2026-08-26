"use client";

import { useEffect, useRef } from "react";
import { toast } from "sonner";
import { useProject } from "@/hooks/useProject";
import { useLiveProject } from "@/hooks/useLiveProject";
import { useTwinStore } from "@/store/twin-store";

// Establishes the live WebSocket connection for the active project once,
// at the layout level, so every dashboard page shares the same feed
// instead of each page opening its own socket. Also toasts on new alerts.
export function LiveDataBoundary({ children }: { children: React.ReactNode }) {
  const { project } = useProject();
  useLiveProject(project?.id);

  const alerts = useTwinStore((s) => s.alerts);
  const seenCount = useRef(0);

  useEffect(() => {
    const newest = alerts[0];
    if (newest && alerts.length > seenCount.current && seenCount.current > 0) {
      toast[newest.severity === "critical" ? "error" : "warning"](newest.title, {
        description: newest.ai_explanation ?? undefined,
      });
    }
    seenCount.current = alerts.length;
  }, [alerts]);

  return <>{children}</>;
}
