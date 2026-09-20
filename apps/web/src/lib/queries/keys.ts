/** Every query key in one place, so an invalidation never misses a screen. */

export const keys = {
  me: ["me"] as const,
  profile: ["profile"] as const,
  myFarms: ["my-farms"] as const,
  farmMembers: (farmId: string) => ["farm-members", farmId] as const,
  farmSettings: (farmId: string) => ["farm-settings", farmId] as const,
  animals: (filters?: Record<string, string>) => ["animals", filters ?? {}] as const,
  animal: (id: string) => ["animal", id] as const,
  weights: (id: string) => ["weights", id] as const,
  feed: (id: string) => ["feed", id] as const,
  production: (id: string) => ["production", id] as const,
  health: (id: string) => ["health", id] as const,
  photos: (id: string) => ["photos", id] as const,
  feedItems: ["feed-items"] as const,
  listings: ["listings"] as const,
  summary: (days: number) => ["summary", days] as const,
  alerts: ["alerts"] as const,
  herdStats: ["herd-stats"] as const,
  species: ["species"] as const,
  breeds: (speciesId: string) => ["breeds", speciesId] as const,
};

/** After any entry is saved, these are the screens that change. */
export function animalTouched(id: string) {
  return [
    keys.animal(id),
    ["animals"],
    keys.summary(30),
    keys.alerts,
    keys.herdStats,
    keys.listings,
  ];
}
