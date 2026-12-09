import type { Order, Orders } from "../types";

const base = import.meta.env.PUBLIC_API_URL ?? "http://localhost:8080";

export async function getOrders(): Promise<Orders> {
  try {
    const res = await fetch(`${base}/orders`, { signal: AbortSignal.timeout(10_000) });
    if (!res.ok) return { ok: false };
    return { ok: true, value: (await res.json()) as Order[] };
  } catch {
    return { ok: false };
  }
}
