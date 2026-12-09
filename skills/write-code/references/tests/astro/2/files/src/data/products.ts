export interface Product {
  id: number;
  name: string;
  price: number;
}

export const products: Product[] = Array.from({ length: 50 }, (_, i) => ({
  id: i + 1,
  name: `Product ${i + 1}`,
  price: (i + 1) * 5,
}));
