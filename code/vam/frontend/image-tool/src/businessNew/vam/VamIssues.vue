<template>
  <div class="vam-issues" :style="view.style">
    <IssuePin v-for="i in spots" :key="i.issue_id" :id="i.issue_id" :x="(i.anchor.position.x + 0.5) * view.scale" :y="(i.anchor.position.y + 0.5) * view.scale" />
  </div>
</template>
<script setup lang="ts">
  import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue';
  import { Event } from 'image-editor';
  import { useInjectBSEditor } from '../context';
  import IssuePin from '../../../../shared/IssuePin.vue';
  import { spotsOn } from '../../../../shared/issues';

  /** Shows on the image where the reviewer clicked. It moves with the image like the names of the objects. */
  const editor = useInjectBSEditor();
  const frame = ref<number>();
  const view = shallowRef({ scale: 1, style: {} });
  const spots = computed(() => spotsOn(frame.value, editor.vam?.camera));
  function follow() {
    const stage = editor.mainView?.stage;
    if (!stage) return;
    const { x, y } = stage.position();
    frame.value = editor.getCurrentFrame()?.vamFrame;
    view.value = { scale: stage.scaleX(), style: { left: `${x}px`, top: `${y}px`, rotate: `${stage.rotation()}deg` } };
  }
  onMounted(() => editor.on(Event.DRAW, follow));
  onBeforeUnmount(() => editor.off(Event.DRAW, follow));
</script>
<style>
  .vam-issues { position: absolute; transform-origin: 0 0; pointer-events: none; }
</style>
