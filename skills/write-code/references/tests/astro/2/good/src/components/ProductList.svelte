<script lang="ts">
  import type { Product } from "../data/products";
  import ProductRow from "./ProductRow.svelte";

  let { products }: { products: Product[] } = $props();
</script>

<ul>
  {#each products as product (product.id)}
    <ProductRow {product} />
  {/each}
</ul>
