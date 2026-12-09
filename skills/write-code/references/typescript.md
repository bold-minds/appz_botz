# TypeScript

Read when: writing or changing TypeScript code, its tests included.

## API data

**R1. Write each field of an API response as the API names it, snake_case; never rename it to camelCase.**
Source: code.md, "snake_case for every JSON field, browser-facing APIs included"
Good:
```ts
export interface Order {
  order_id: string;
  placed_at: string;
}
```
Bad:
```ts
export interface Order {
  orderId: string;
  placedAt: string;
}
```

**R2. Give every `fetch` a time limit with `signal: AbortSignal.timeout(ms)`.**
Source: code.md, "Every call that leaves the program (a network call, a child process) has a time limit."
Good:
```ts
const res = await fetch("/api/orders", { signal: AbortSignal.timeout(10_000) });
```
Bad:
```ts
const res = await fetch("/api/orders");
```

## Errors

**R3. Return a result (`{ ok: true, value }` or `{ ok: false }` with its reason) for a failure the caller expects, such as a missing record; throw only for a defect.**
Source: typescript.md, "Use the Result pattern instead of throwing for expected errors"
Good:
```ts
type Found = { ok: true; value: Order } | { ok: false; error: "not_found" };

async function findOrder(id: string): Promise<Found> {
  const res = await fetch(`/api/orders/${id}`, { signal: AbortSignal.timeout(10_000) });
  if (res.status === 404) return { ok: false, error: "not_found" };
  return { ok: true, value: (await res.json()) as Order };
}
```
Bad:
```ts
async function findOrder(id: string): Promise<Order> {
  const res = await fetch(`/api/orders/${id}`, { signal: AbortSignal.timeout(10_000) });
  if (res.status === 404) throw new Error("not found");
  return (await res.json()) as Order;
}
```
