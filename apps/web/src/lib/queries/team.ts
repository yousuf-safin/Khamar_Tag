"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { keys } from "@/lib/queries/keys";
import type { Invitation, InvitationCreate, Member, MemberUpdate } from "@/lib/types";

export function useMembers(farmId: string) {
  return useQuery({
    queryKey: keys.farmMembers(farmId),
    queryFn: () => api<Member[]>(`/farms/${farmId}/members`),
    enabled: Boolean(farmId),
  });
}

export function useInviteMember(farmId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: InvitationCreate) =>
      api<Invitation>(`/farms/${farmId}/invitations`, { method: "POST", body }),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.farmMembers(farmId) }),
  });
}

export function useUpdateMember(farmId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ memberId, body }: { memberId: string; body: MemberUpdate }) =>
      api<Member>(`/farms/${farmId}/members/${memberId}`, { method: "PATCH", body }),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.farmMembers(farmId) }),
  });
}

export function useRemoveMember(farmId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (memberId: string) =>
      api<void>(`/farms/${farmId}/members/${memberId}`, { method: "DELETE" }),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.farmMembers(farmId) }),
  });
}
