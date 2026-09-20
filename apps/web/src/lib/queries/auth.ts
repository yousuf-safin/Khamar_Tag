"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { api, getToken, setFarmId, setToken } from "@/lib/api-client";
import { keys } from "@/lib/queries/keys";
import type { Me, Token } from "@/lib/types";

export function useMe() {
  return useQuery({
    queryKey: keys.me,
    queryFn: () => api<Me>("/auth/me"),
    // No token means no request — a signed-out visitor should not see a 401.
    enabled: typeof window !== "undefined" && getToken() !== null,
    retry: false,
  });
}

export function useLogin() {
  const router = useRouter();
  const client = useQueryClient();

  return useMutation({
    mutationFn: (body: { phone: string; password: string }) =>
      api<Token>("/auth/login", { method: "POST", body, anonymous: true }),
    onSuccess: (token) => {
      setToken(token.access_token);
      setFarmId(null); // a stale farm choice from a previous account is invalid here
      client.clear();
      router.replace("/");
    },
  });
}

export function useRegister() {
  const router = useRouter();
  const client = useQueryClient();

  return useMutation({
    mutationFn: (body: {
      phone: string;
      password: string;
      name: string;
      farm_name?: string;
      district?: string;
      upazila?: string;
    }) => api<Token>("/auth/register", { method: "POST", body, anonymous: true }),
    onSuccess: (token) => {
      setToken(token.access_token);
      setFarmId(null);
      client.clear();
      router.replace("/");
    },
  });
}

export function useLogout() {
  const router = useRouter();
  const client = useQueryClient();
  return () => {
    setToken(null);
    setFarmId(null);
    client.clear();
    router.replace("/login");
  };
}
