<template>
  <FrameStrip :frames="frames" :index="editor.state.frameIndex" :busy="editor.bsState.doing.saving" :loading="loading" @go="move">
    <template v-if="editor.bsState.vam?.editing" #start><span id="vam-steps"></span></template>
  </FrameStrip>
</template>
<script setup lang="ts">
  import { computed, ref, onBeforeUnmount } from 'vue';
  import FrameStrip from '../../../../shared/FrameStrip.vue';
  import { useInjectBSEditor } from '../context';
  const editor = useInjectBSEditor();
  const loading = ref(false);
  async function move(idx:number) {
    const state = editor.state;
    if (idx < 0 || idx >= state.frames.length || idx === state.frameIndex || loading.value ||
        editor.vam?.maskInProgress || editor.bsState.doing.saving) return;
    loading.value = true;
    const drawing = state.activeTool === 'rect';
    try {
      editor.mainView.disableDraw();
      await editor.switchFrame(idx);
      if (drawing && editor.bsState.vam?.editing) {
        editor.selectObject();
        editor.mainView.enableDraw('rect');
      }
    } finally { loading.value = false; }
  }
  function key(e:KeyboardEvent) {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.isComposing ||
      (e.target as HTMLElement)?.closest('input,textarea,select,[contenteditable=true]')) return;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      e.stopImmediatePropagation();
      
      move(editor.state.frameIndex + (e.key === 'ArrowRight' ? 1 : -1));
    }
  }
  window.addEventListener('keydown', key, true);
  onBeforeUnmount(() => window.removeEventListener('keydown',key,true));
  const issues = ref(new Set<number>());
  function mark(e: any) { issues.value = new Set(e.detail.map((i:any) => i.anchor.frame)); }
  window.addEventListener('vam-issues', mark);
  onBeforeUnmount(() => window.removeEventListener('vam-issues', mark));
  const version = ref(0);
  const refresh = () => { version.value++; };
  const events = ['vam-refresh', 'vam-mask-update', 'vam-labels-loaded'];
  events.forEach(e => window.addEventListener(e, refresh));
  onBeforeUnmount(() => events.forEach(e => window.removeEventListener(e, refresh)));
  const frames = computed(() => {
    void version.value;
    return editor.state.frames.map((f:any) => ({ frame: f.vamFrame, state: status(f), issue: issues.value.has(f.vamFrame) }));
  });
  function status(frame:any) {
    const session = editor.vam!;
    if (frame.needSave) return 'unsaved' as const;
    if (!session.task) return 'loading' as const;
    const labeled = session.isBox
      ? editor.dataManager.getFrameObject(frame.id)?.some((e:any) => !e.userData.outside)
      : session.masks.list.some(item=>item.frame === frame.vamFrame);
    return labeled ? 'labeled' as const : 'empty' as const;
  }
</script>
