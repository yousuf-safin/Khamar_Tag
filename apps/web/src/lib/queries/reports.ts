"use client";

import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { keys } from "@/lib/queries/keys";
import type { Alerts, HerdStats, Summary } from "@/lib/types";

export function useSummary(days = 30) {
  return useQuery({
    queryKey: keys.summary(days),
    queryFn: () => api<Summary>(`/reports/summary?days=${days}`),
  });
}

export function useAlerts() {
  return useQuery({
    queryKey: keys.alerts,
    queryFn: () => api<Alerts>("/reports/alerts"),
  });
}

export function useHerdStats() {
  return useQuery({
    queryKey: keys.herdStats,
    queryFn: () => api<HerdStats>("/reports/herd-stats"),
  });
}
