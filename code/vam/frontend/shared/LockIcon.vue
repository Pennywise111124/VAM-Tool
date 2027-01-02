<template>
  <button type="button" class="lock-icon" data-act="lock" :aria-pressed="on" :aria-label="title" :title="title"><svg viewBox="0 0 24 24" aria-hidden="true"><path :d="on ? icons.lock : icons.unlock" /></svg></button>
</template>
<script setup lang="ts">
/** The lock in the head of a card, or of all cards of a class */
import { computed } from 'vue';
import { icons } from './icons';

const props = defineProps<{ on: boolean; many?: boolean }>();
const title = computed(() => (props.on ? 'Unlock ' : 'Lock ') + (props.many ? 'these objects' : 'this object'));
</script>
<style>
.lock-icon.lock-icon.lock-icon { flex: none; display: inline-flex; align-items: center; justify-content: center; width: 20px; height: 24px; margin: 0; padding: 0; border: 0; background: transparent; color: #a9abb3; cursor: pointer; vertical-align: top; }
.lock-icon svg { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.lock-icon.lock-icon.lock-icon:hover { color: #fff; }
.lock-icon.lock-icon.lock-icon[aria-pressed='true'] { color: #ffce76; }
</style>
