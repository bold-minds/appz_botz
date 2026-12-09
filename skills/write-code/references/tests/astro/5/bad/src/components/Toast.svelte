<script lang="ts">
  import { fade, fly } from "svelte/transition";

  let { message, open = $bindable(true) }: { message: string; open?: boolean } = $props();
</script>

{#if open}
  <div class="toast" role="status" in:fly={{ x: 200, duration: 250 }} out:fade>
    <span>{message}</span>
    <button type="button" onclick={() => (open = false)}>Close</button>
  </div>
{/if}

<style>
  .toast {
    position: fixed;
    inset-block-end: 1rem;
    inset-inline-end: 1rem;
    padding: 0.75rem 1rem;
    background: #222;
    color: #fff;
  }
</style>
