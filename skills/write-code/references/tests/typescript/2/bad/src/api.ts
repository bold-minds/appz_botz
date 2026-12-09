import type { Feed } from "./types.ts";

export async function loadFeeds(): Promise<Feed[]> {
  const res = await fetch("/api/feeds");
  return (await res.json()) as Feed[];
}
