import type { Feed } from "./types.ts";

export type GotFeed = { ok: true; value: Feed } | { ok: false; error: "not_found" };

export async function getFeed(id: string): Promise<GotFeed> {
  const res = await fetch(`/api/feeds/${id}`, { signal: AbortSignal.timeout(10_000) });
  if (res.status === 404) return { ok: false, error: "not_found" };
  if (!res.ok) throw new Error(`feed ${id}: status ${res.status}`);
  return { ok: true, value: (await res.json()) as Feed };
}
