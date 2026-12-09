export interface Feed {
  feed_id: string;
  feed_name: string;
  last_fetched_at: string;
}

export async function listFeeds(): Promise<Feed[]> {
  const res = await fetch("/api/feeds", { signal: AbortSignal.timeout(10_000) });
  const body = (await res.json()) as { feeds: Feed[] };
  return body.feeds;
}
