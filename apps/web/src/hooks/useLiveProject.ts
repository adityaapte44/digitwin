"use client";

import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api-client";
import { LiveFeedClient } from "@/lib/ws-client";
import { useTwinStore } from "@/store/twin-store";

export function useLiveProject(projectId: string | undefined) {
  const setInitialTwins = useTwinStore((s) => s.setInitialTwins);
  const setInitialAlerts = useTwinStore((s) => s.setInitialAlerts);
  const applyEvent = useTwinStore((s) => s.applyEvent);

  const twinsQuery = useQuery({
    queryKey: ["twins", projectId],
    queryFn: () => api.listTwins(projectId as string),
    enabled: Boolean(projectId),
  });
  const alertsQuery = useQuery({
    queryKey: ["alerts", projectId],
    queryFn: () => api.listAlerts(projectId as string),
    enabled: Boolean(projectId),
  });

  useEffect(() => {
    if (twinsQuery.data) setInitialTwins(twinsQuery.data);
  }, [twinsQuery.data, setInitialTwins]);

  useEffect(() => {
    if (alertsQuery.data) setInitialAlerts(alertsQuery.data);
  }, [alertsQuery.data, setInitialAlerts]);

  useEffect(() => {
    if (!projectId) return;
    const client = new LiveFeedClient(projectId, applyEvent);
    client.connect();
    return () => client.disconnect();
  }, [projectId, applyEvent]);

  return { isLoading: twinsQuery.isLoading || alertsQuery.isLoading };
}
