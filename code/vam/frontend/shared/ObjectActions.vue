<template>
  <div v-if="data && (eye || editable && keys.length)" class="actions" role="toolbar" aria-label="Object">
    <button v-if="editable && interpolates" title="Previous keyframe" aria-label="Previous keyframe" :disabled="near(-1) === undefined" @click="$emit('go', near(-1))"><svg viewBox="0 0 24 24"><path d="M15 6l-6 6 6 6" /></svg></button>
    <template v-if="editable">
      <button v-for="k in keys" :key="k" :data-act="k" :aria-label="NAMES[k]" :aria-pressed="PRESSED.includes(k) ? on(k) : undefined" :aria-disabled="!!why(k)" :title="why(k) || NAMES[k] + ' (' + caps(KEYS[kind][k]).join('+') + ')'" @click="run(k)"><svg viewBox="0 0 24 24"><path :d="icons[k]" /></svg></button>
    </template>
    <button v-if="eye && editable" data-act="lock" :aria-pressed="locked" :aria-label="NAMES.lock" :title="(locked ? 'Unlock this object' : 'Lock this object') + ' (' + KEYS[kind].lock + ')'" @click="run('lock')"><svg viewBox="0 0 24 24"><path :d="locked ? icons.lock : icons.unlock" /></svg></button>
    <button v-if="eye" data-act="hide" :aria-pressed="veiled" :aria-label="NAMES.hide" :title="(veiled ? 'Show this object' : 'Hide this object') + ' (H)'" @click="run('hide')"><svg viewBox="0 0 24 24"><path :d="icons.hide" /><path v-if="veiled" d="M4 21L20 3" /></svg></button>
    <button v-if="editable && interpolates" title="Next keyframe" aria-label="Next keyframe" :disabled="near(1) === undefined" @click="$emit('go', near(1))"><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6" /></svg></button>
  </div>
</template>
<script setup lang="ts">
/** The row of buttons on the card of an object, as in CVAT. The rules are in the tools of the editor. */
import { computed } from 'vue';
import { NAMES, KEYS, EditorKind, caps } from './commands';
import { icons } from './icons';

const PRESSED = ['keyframe', 'occluded', 'outside'];
const props = defineProps<{ tools: any; data?: any; kind: EditorKind; editable: boolean; frame?: number; revision: number; eye?: boolean }>();
const emit = defineEmits<{ (e: 'go', frame: number | undefined): void; (e: 'changed'): void }>();
const interpolates = computed(() => props.kind !== 'mask2d' && !props.data?.single);
const veiled = computed(() => (void props.revision, props.tools.isVeiled(props.data?.trackId)));
const locked = computed(() => (void props.revision, props.tools.locks.has(props.data?.trackId)));
/** Delete has its key and the list of instances. */
const keys = computed(() => props.kind === 'mask2d' ? [] : [...(interpolates.value ? ['keyframe'] : []), 'occluded', 'outside']);
const on = (k: string) => (void props.revision, k === 'keyframe' ? !props.data.computed : !!props.data[k]);
function why(k: string): string {
  void props.revision;
  return props.tools.problem(k);
}
function near(direction: 1 | -1): number | undefined {
  void props.revision;
  const frames: number[] = props.tools.keyframes(props.data?.trackId).filter((e: number) => (e - (props.frame as number)) * direction > 0);
  return direction > 0 ? frames[0] : frames[frames.length - 1];
}
function run(k: string) {
  const { tools } = props;
  if (!['hide', 'lock'].includes(k) && why(k)) return;
  if (k === 'hide') tools.veil([props.data.trackId]);
  else if (k === 'lock') tools.lock([props.data.trackId]);
  else if (k === 'keyframe') tools.toggleKeyframe();
  else if (k === 'occluded') tools.toggleOccluded();
  else tools.toggleOutside();
  emit('changed');
}
</script>
<style scoped>
.actions { display: flex; gap: 2px; }
.actions button { flex: 0 1 28px; min-width: 0; height: 24px; padding: 0; border-color: transparent; border-radius: 4px; background: transparent; color: #bec1ca; }
.actions button:hover:enabled { background: #4a494f; color: #fff; }
.actions svg { display: block; margin: auto; width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linejoin: round; stroke-linecap: round; }
.actions button[aria-pressed='true'] { background: #57ccef; color: #10222b; }
.actions button[aria-disabled='true'] { opacity: .45; cursor: default; }
</style>
