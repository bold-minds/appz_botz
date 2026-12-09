export interface Order {
  order_id: string;
  placed_at: string;
  total: number;
}

export type Orders = { ok: true; value: Order[] } | { ok: false };
