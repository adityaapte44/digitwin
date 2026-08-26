import type { Alert, AskResponse, Project, TimelinePoint, TwinObject } from "@/lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    credentials: "include",
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  listProjects: () => request<Project[]>("/api/v1/projects"),
  getProject: (projectId: string) => request<Project>(`/api/v1/projects/${projectId}`),
  listTwins: (projectId: string) => request<TwinObject[]>(`/api/v1/projects/${projectId}/twins`),
  getTwin: (twinId: string) => request<TwinObject>(`/api/v1/twins/${twinId}`),
  getTimeline: (twinId: string, start?: string, end?: string) => {
    const params = new URLSearchParams();
    if (start) params.set("start", start);
    if (end) params.set("end", end);
    const qs = params.toString();
    return request<TimelinePoint[]>(`/api/v1/twins/${twinId}/timeline${qs ? `?${qs}` : ""}`);
  },
  listAlerts: (projectId: string, status?: string) => {
    const params = new URLSearchParams({ project_id: projectId });
    if (status) params.set("status", status);
    return request<Alert[]>(`/api/v1/alerts?${params.toString()}`);
  },
  updateAlertStatus: (alertId: string, status: string) =>
    request<Alert>(`/api/v1/alerts/${alertId}`, { method: "PATCH", body: JSON.stringify({ status }) }),
  askAi: (projectId: string, question: string, twinObjectId?: string) =>
    request<AskResponse>("/api/v1/ai/ask", {
      method: "POST",
      body: JSON.stringify({ project_id: projectId, question, twin_object_id: twinObjectId ?? null }),
    }),
  login: (email: string, password: string) =>
    request<{ access_token: string }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
};
