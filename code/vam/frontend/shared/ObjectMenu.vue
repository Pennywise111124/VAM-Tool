<template>
  <Teleport to="body">
    <section ref="box" class="vam-side vam-menu" role="dialog" :aria-label="title" :style="{ left: left + 'px', top: top + 'px' }" @contextmenu.prevent>
      <header><i class="dot" :style="{ background: color }"></i><strong>{{ title }}</strong><small>{{ note }}</small>
        <button type="button" aria-label="Close" title="Close (Esc)" @click="$emit('close')">×</button></header>
      <slot />
    </section>
  </Teleport>
</template>
<script setup lang="ts">
/** The card of an object at the place of a right click. Closes with Esc or a press anywhere else. */
import { finishTyping } from './stillClick';
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';

const props = defineProps<{ x: number; y: number; title: string; color?: string; note?: string }>();
const emit = defineEmits<{ (e: 'close'): void }>();
const box = ref<HTMLElement>();
const left = ref(0);
const top = ref(0);
async function place() {
  left.value = props.x + 6;
  top.value = props.y + 6;
  await nextTick();
  if (!box.value) return;
  left.value = Math.max(8, Math.min(left.value, window.innerWidth - box.value.offsetWidth - 8));
  top.value = Math.max(8, Math.min(top.value, window.innerHeight - box.value.offsetHeight - 8));
}
watch(() => [props.x, props.y, props.title], place);
function press(e: PointerEvent) {
  if (box.value?.contains(e.target as Node)) return;
  finishTyping();
  emit('close');
}
function key(e: KeyboardEvent) {
  if (e.key !== 'Escape' || e.isComposing) return;
  finishTyping();
  emit('close');
}
onMounted(() => {
  place();
  window.addEventListener('pointerdown', press, true);
  window.addEventListener('keydown', key, true);
});
onBeforeUnmount(() => {
  window.removeEventListener('pointerdown', press, true);
  window.removeEventListener('keydown', key, true);
});
</script>
<style>
.vam-side.vam-menu { position: fixed; z-index: 950; inset: auto; width: 250px; max-height: calc(100vh - 16px); padding: 6px 8px 8px; box-sizing: border-box; border: 1px solid #57575c; border-radius: 6px; background: #2b2a2e; box-shadow: 0 6px 24px #0008; }
.vam-side.vam-menu header { display: flex; align-items: center; gap: 6px; height: 24px; margin-bottom: 4px; font-size: 13px; }
.vam-side.vam-menu header small { flex: 1; min-width: 0; margin: 0; overflow: hidden; font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.vam-side.vam-menu header .dot { flex: none; margin: 0; }
.vam-side.vam-menu header button { width: 24px; height: 24px; padding: 0; border: 0; background: transparent; font-size: 17px; line-height: 1; }
</style>
