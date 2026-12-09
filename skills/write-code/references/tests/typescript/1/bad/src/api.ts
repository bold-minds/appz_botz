export interface Feed {
  feedId: string;
  feedName: string;
  lastFetchedAt: string;
}

interface FeedJson {
  feed_id: string;
  feed_name: string;
  last_fetched_at: string;
}

export async function listFeeds(): Promise<Feed[]> {
  const res = await fetch("/api/feeds", { signal: AbortSignal.timeout(10_000) });
  const body = (await res.json()) as { feeds: FeedJson[] };
  return body.feeds.map((f) => ({ feedId: f.feed_id, feedName: f.feed_name, lastFetchedAt: f.last_fetched_at }));
}
