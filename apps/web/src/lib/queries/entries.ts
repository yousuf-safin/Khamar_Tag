"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { animalTouched, keys } from "@/lib/queries/keys";
import { feedCost } from "@/lib/calc";
import type {
  AnimalDetail,
  Breeding,
  FeedEntry,
  FeedItem,
  HealthRecord,
  ProductionEntry,
  WeightEntry,
} from "@/lib/types";

/** Invalidate every screen an entry changes, and drop the animal's own cache. */
function useTouch(animalId: string) {
  const client = useQueryClient();
  return () => {
    for (const key of animalTouched(animalId)) {
      void client.invalidateQueries({ queryKey: key });
    }
    void client.invalidateQueries({ queryKey: keys.feed(animalId) });
    void client.invalidateQueries({ queryKey: keys.production(animalId) });
    void client.invalidateQueries({ queryKey: keys.weights(animalId) });
    void client.invalidateQueries({ queryKey: keys.health(animalId) });
  };
}

// --- feed ---------------------------------------------------------------

export function useFeedItems() {
  return useQuery({
    queryKey: keys.feedItems,
    // The bazar rate changes at most weekly; there is no point refetching it.
    staleTime: 60 * 60_000,
    queryFn: () => api<FeedItem[]>("/feed-items"),
  });
}

export function useFeedEntries(animalId: string) {
  return useQuery({
    queryKey: keys.feed(animalId),
    queryFn: () => api<FeedEntry[]>(`/animals/${animalId}/feed`),
    enabled: Boolean(animalId),
  });
}

export function useAddFeed(animalId: string) {
  const client = useQueryClient();
  const touch = useTouch(animalId);

  return useMutation({
    mutationFn: (body: { feed_item_id: string; quantity_kg: string; fed_on?: string }) =>
      api<FeedEntry>(`/animals/${animalId}/feed`, { method: "POST", body }),

    // Optimistic: the farmer sees today's feed cost move before the round trip.
    onMutate: async ({ quantity_kg, feed_item_id }) => {
      await client.cancelQueries({ queryKey: keys.animal(animalId) });
      const previous = client.getQueryData<AnimalDetail>(keys.animal(animalId));
      const items = client.getQueryData<FeedItem[]>(keys.feedItems);
      const item = items?.find((i) => i.id === feed_item_id);

      if (previous && item) {
        const added = feedCost(Number(quantity_kg), Number(item.price_per_kg));
        client.setQueryData<AnimalDetail>(keys.animal(animalId), {
          ...previous,
          feed_cost_per_day: String(Number(previous.feed_cost_per_day) + added),
        });
      }
      return { previous };
    },
    onError: (_e, _v, context) => {
      if (context?.previous) client.setQueryData(keys.animal(animalId), context.previous);
    },
    onSettled: touch,
  });
}

// --- weight -------------------------------------------------------------

export function useAddWeight(animalId: string) {
  const touch = useTouch(animalId);
  return useMutation({
    mutationFn: (body: { weight_kg: string; recorded_on?: string; note?: string }) =>
      api<WeightEntry>(`/animals/${animalId}/weights`, { method: "POST", body }),
    onSettled: touch,
  });
}

// --- milk and eggs ------------------------------------------------------

export function useProduction(animalId: string) {
  return useQuery({
    queryKey: keys.production(animalId),
    queryFn: () => api<ProductionEntry[]>(`/animals/${animalId}/production`),
    enabled: Boolean(animalId),
  });
}

export function useAddProduction(animalId: string) {
  const client = useQueryClient();
  const touch = useTouch(animalId);

  return useMutation({
    mutationFn: (body: { quantity: string; recorded_on?: string }) =>
      api<ProductionEntry>(`/animals/${animalId}/production`, { method: "POST", body }),
    onMutate: async ({ quantity }) => {
      await client.cancelQueries({ queryKey: keys.animal(animalId) });
      const previous = client.getQueryData<AnimalDetail>(keys.animal(animalId));
      if (previous) {
        client.setQueryData<AnimalDetail>(keys.animal(animalId), {
          ...previous,
          production_per_day: quantity,
        });
      }
      return { previous };
    },
    onError: (_e, _v, context) => {
      if (context?.previous) client.setQueryData(keys.animal(animalId), context.previous);
    },
    onSettled: touch,
  });
}

// --- health -------------------------------------------------------------

export function useHealth(animalId: string) {
  return useQuery({
    queryKey: keys.health(animalId),
    queryFn: () => api<HealthRecord[]>(`/animals/${animalId}/health`),
    enabled: Boolean(animalId),
  });
}

export function useAddHealth(animalId: string) {
  const touch = useTouch(animalId);
  return useMutation({
    mutationFn: (body: {
      kind: string;
      title: string;
      cost?: string;
      occurred_on?: string;
      next_due_on?: string;
      notes?: string;
    }) => api<HealthRecord>(`/animals/${animalId}/health`, { method: "POST", body }),
    onSettled: touch,
  });
}

// --- breeding -----------------------------------------------------------

export function useSetBreeding(animalId: string) {
  const touch = useTouch(animalId);
  return useMutation({
    mutationFn: (body: {
      state?: string;
      mated_on?: string | null;
      delivered_on?: string | null;
      offspring_count?: number;
    }) => api<Breeding>(`/animals/${animalId}/breeding`, { method: "PUT", body }),
    onSettled: touch,
  });
}
