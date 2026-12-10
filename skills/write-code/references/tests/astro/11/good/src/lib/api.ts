import { API_URL } from "astro:env/server";

export const listOrders = () => fetch(`${API_URL}/api/orders`, { signal: AbortSignal.timeout(10_000) });
