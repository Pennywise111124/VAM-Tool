<template>
  <i class="vam-pin" :style="{ transform: `translate(${x}px, ${y}px)` }">#{{ id }}</i>
</template>
<script setup lang="ts">
/** Marks the spot of an issue. The ring is around (x, y) of the element it is in. */
defineProps<{ id: number; x: number; y: number }>();
</script>
<style>
.vam-pin { position: absolute; left: 0; top: 0; z-index: 10; pointer-events: none; font-style: normal; }
.vam-pin { width: 0; height: 0; font: 600 12px/20px 'Segoe UI', sans-serif; white-space: nowrap; color: #fff; text-indent: 14px; text-shadow: 0 0 3px #000, 0 0 3px #000; }
.vam-pin::before { content: ''; position: absolute; left: -9px; top: -9px; box-sizing: border-box; width: 18px; height: 18px; border: 2px solid #ff5656; border-radius: 50%; box-shadow: 0 0 0 2px #fff, inset 0 0 0 2px #fff; }
</style>
