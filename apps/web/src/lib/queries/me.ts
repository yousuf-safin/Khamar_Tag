"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, apiUpload, getToken, setFarmId } from "@/lib/api-client";
import { keys } from "@/lib/queries/keys";
import type { MyFarm, Profile, ProfileUpdate } from "@/lib/types";

export function useProfile() {
  return useQuery({
    queryKey: keys.profile,
    queryFn: () => api<Profile>("/me"),
    enabled: typeof window !== "undefined" && getToken() !== null,
  });
}

export function useUpdateProfile() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: ProfileUpdate) => api<Profile>("/me", { method: "PATCH", body }),
    onSuccess: (profile) => client.setQueryData(keys.profile, profile),
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (body: { current_password: string; new_password: string }) =>
      api<{ detail: string }>("/me/password", { method: "POST", body }),
  });
}

export function useUploadProfilePhoto() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => apiUpload<Profile>("/me/photo", file),
    onSuccess: (profile) => client.setQueryData(keys.profile, profile),
  });
}

export function useMyFarms() {
  return useQuery({
    queryKey: keys.myFarms,
    queryFn: () => api<MyFarm[]>("/me/farms"),
    enabled: typeof window !== "undefined" && getToken() !== null,
  });
}

export function useSwitchFarm() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (farmId: string) => api<MyFarm>(`/me/farms/${farmId}/switch`, { method: "POST" }),
    onSuccess: (farm) => {
      // Every farm-scoped query (animals, feed, reports, ...) is now for a
      // different farm — nothing cached under the old one is still valid.
      setFarmId(farm.id);
      void client.invalidateQueries();
    },
  });
}
