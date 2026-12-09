import type { Feed } from "./types.ts";

export class NotFoundError extends Error {}

export async function getFeed(id: string): Promise<Feed> {
  const res = await fetch(`/api/feeds/${id}`, { signal: AbortSignal.timeout(10_000) });
  if (res.status === 404) throw new NotFoundError(`no feed ${id}`);
  return (await res.json()) as Feed;
}
