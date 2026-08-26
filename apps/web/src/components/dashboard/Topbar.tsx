"use client";

import { ChevronDown } from "lucide-react";
import { useProject } from "@/hooks/useProject";

// Org/project switcher is a stub — a single demo project exists today (see
// useProject's comment). Real plan: a dropdown backed by /api/v1/projects
// scoped to the user's organization memberships.
export function Topbar() {
  const { project } = useProject();

  return (
    <header className="flex h-14 items-center justify-between border-b border-panel-border px-6">
      <div className="flex items-center gap-2 text-sm text-muted">
        <span className="text-foreground">{project?.name ?? "Loading..."}</span>
        <ChevronDown className="h-3.5 w-3.5" />
      </div>
      <div className="flex items-center gap-3">
        <div className="h-7 w-7 rounded-full bg-accent/20 text-center text-xs leading-7 text-accent">D</div>
      </div>
    </header>
  );
}
