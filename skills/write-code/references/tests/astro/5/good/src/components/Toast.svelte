<script lang="ts">
  let { message, open = $bindable(true) }: { message: string; open?: boolean } = $props();
</script>

{#if open}
  <div class="toast" role="status">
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

  @media (prefers-reduced-motion: no-preference) {
    .toast {
      animation: slide-in 250ms ease-out;
    }

    @keyframes slide-in {
      from {
        transform: translateX(100%);
        opacity: 0;
      }
    }
  }
</style>
