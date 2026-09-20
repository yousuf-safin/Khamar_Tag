"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { keys } from "@/lib/queries/keys";
import type { FarmSettings, FarmSettingsUpdate } from "@/lib/types";

export function useFarmSettings(farmId: string) {
  return useQuery({
    queryKey: keys.farmSettings(farmId),
    queryFn: () => api<FarmSettings>(`/farms/${farmId}/settings`),
    enabled: Boolean(farmId),
  });
}

export function useUpdateFarmSettings(farmId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: FarmSettingsUpdate) =>
      api<FarmSettings>(`/farms/${farmId}/settings`, { method: "PATCH", body }),
    onSuccess: (settings) => client.setQueryData(keys.farmSettings(farmId), settings),
  });
}
