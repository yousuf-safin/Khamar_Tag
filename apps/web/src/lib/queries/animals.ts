"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { animalTouched, keys } from "@/lib/queries/keys";
import type { Animal, AnimalCreate, AnimalDetail } from "@/lib/types";

export type HerdFilter = {
  species?: string;
  sex?: string;
  for_sale?: string;
};

function query(filters: HerdFilter): string {
  const params = new URLSearchParams();
  for (const [k, v] of Object.entries(filters)) if (v) params.set(k, v);
  const s = params.toString();
  return s ? `?${s}` : "";
}

export function useAnimals(filters: HerdFilter = {}) {
  return useQuery({
    queryKey: keys.animals(filters as Record<string, string>),
    queryFn: () => api<Animal[]>(`/animals${query(filters)}`),
  });
}

export function useAnimal(id: string) {
  return useQuery({
    queryKey: keys.animal(id),
    queryFn: () => api<AnimalDetail>(`/animals/${id}`),
    enabled: Boolean(id),
  });
}

export function useCreateAnimal() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: AnimalCreate) =>
      api<AnimalDetail>("/animals", { method: "POST", body }),
    onSuccess: (animal) => {
      client.setQueryData(keys.animal(animal.id), animal);
      for (const key of animalTouched(animal.id)) {
        void client.invalidateQueries({ queryKey: key });
      }
    },
  });
}

export function useUpdateAnimalTag(animalId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (tag: string) =>
      api<AnimalDetail>(`/animals/${animalId}/tag`, { method: "PATCH", body: { tag } }),
    onSuccess: (animal) => {
      client.setQueryData(keys.animal(animalId), animal);
      for (const key of animalTouched(animalId)) {
        void client.invalidateQueries({ queryKey: key });
      }
    },
  });
}

export function useListings() {
  return useQuery({
    queryKey: keys.listings,
    queryFn: () => api<Animal[]>("/listings"),
  });
}

export function useListForSale(animalId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (asking_price: string) =>
      api<AnimalDetail>(`/animals/${animalId}/listing`, {
        method: "POST",
        body: { asking_price },
      }),
    onSuccess: (animal) => {
      client.setQueryData(keys.animal(animalId), animal);
      for (const key of animalTouched(animalId)) {
        void client.invalidateQueries({ queryKey: key });
      }
    },
  });
}

export function useDelist(animalId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api<AnimalDetail>(`/animals/${animalId}/listing`, { method: "DELETE" }),
    onSuccess: (animal) => {
      client.setQueryData(keys.animal(animalId), animal);
      for (const key of animalTouched(animalId)) {
        void client.invalidateQueries({ queryKey: key });
      }
    },
  });
}
