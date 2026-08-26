"use client";

import { createContext, useContext } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api-client";
import type { Project } from "@/lib/types";

interface ProjectContextValue {
  project: Project | undefined;
  isLoading: boolean;
  error: unknown;
}

const ProjectContext = createContext<ProjectContextValue | null>(null);

// Single-project demo: fetches the project list and uses the first one.
// Real plan: an org/project switcher (see the stub dropdown in the
// dashboard layout) would let the user pick among several.
export function ProjectProvider({ children }: { children: React.ReactNode }) {
  const { data, isLoading, error } = useQuery({ queryKey: ["projects"], queryFn: api.listProjects });
  const project = data?.[0];

  return <ProjectContext.Provider value={{ project, isLoading, error }}>{children}</ProjectContext.Provider>;
}

export function useProject(): ProjectContextValue {
  const ctx = useContext(ProjectContext);
  if (!ctx) throw new Error("useProject must be used within ProjectProvider");
  return ctx;
}
