"use client";

import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import { keys } from "@/lib/queries/keys";
import type { Breed, SpeciesCatalogueItem } from "@/lib/types";

/** The catalogue barely changes — a farmer never edits it, only a super
 * admin does, in a different screen entirely. */
const CATALOGUE_STALE_TIME = 60 * 60_000;

export function useSpecies() {
  return useQuery({
    queryKey: keys.species,
    queryFn: () => api<SpeciesCatalogueItem[]>("/species"),
    staleTime: CATALOGUE_STALE_TIME,
  });
}

export function useBreeds(speciesId: string | undefined) {
  return useQuery({
    queryKey: keys.breeds(speciesId ?? ""),
    queryFn: () => api<Breed[]>(`/species/${speciesId}/breeds`),
    enabled: Boolean(speciesId),
    staleTime: CATALOGUE_STALE_TIME,
  });
}
