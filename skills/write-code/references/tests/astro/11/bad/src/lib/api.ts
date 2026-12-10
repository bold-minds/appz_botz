const API_URL = process.env.API_URL ?? "http://localhost:8080";

export const listOrders = () => fetch(`${API_URL}/api/orders`, { signal: AbortSignal.timeout(10_000) });
