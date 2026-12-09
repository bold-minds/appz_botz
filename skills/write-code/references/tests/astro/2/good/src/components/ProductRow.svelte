<script lang="ts">
  import type { Product } from "../data/products";

  let { product }: { product: Product } = $props();
  let added = $state(false);
</script>

<li>
  <span>{product.name}</span>
  <span>${product.price}</span>
  <button type="button" disabled={added} onclick={() => (added = true)}>
    {added ? "Added" : "Add to cart"}
  </button>
</li>
