import type { Feed } from "./types.ts";

export async function loadFeeds(): Promise<Feed[]> {
  const res = await fetch("/api/feeds", { signal: AbortSignal.timeout(10_000) });
  return (await res.json()) as Feed[];
}
