<template>
  <section class="vam-frames" aria-label="Frames of the task">
    <div v-if="$slots.start" class="buttons start"><slot name="start" /></div>
    <div class="buttons">
      <button v-for="b in buttons" :key="b.name" :aria-label="b.name" :title="b.name + (b.key ? ' (' + b.key + ')' : '')" :data-go="b.id" :disabled="b.off" @click="b.run">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="b.icon" /></svg>
      </button>
    </div>
    <div class="track" :style="{ '--n': frames.length }">
      <span v-for="(f, n) in frames" :key="f.frame" :data-state="f.state" :class="{ on: n === shown, issue: f.issue }"></span>
      <input type="range" min="0" :max="Math.max(0, frames.length - 1)" :value="shown" :disabled="busy" aria-label="Frame" :aria-valuetext="tell(frames[shown])"
        ref="slider" :title="hover" @mousemove="look" @input="aim = +$event.target.value" @change="slide" @pointerdown="byKey = false" @keydown.stop="byKey = true" />
    </div>
    <label class="number" title="Type a frame number and press Enter (`)"><input ref="field" type="number" :min="frames[0]?.frame" :max="last?.frame" :value="frames[shown]?.frame"
      aria-label="Frame number" @focus="$event.target.select()" @keydown.enter="$event.target.blur()" @change="jump" /> / {{ last?.frame }}</label>
    <button ref="opener" class="icon" aria-label="Find a frame" title="Find a frame" :aria-expanded="finding" @click="open"><svg viewBox="0 0 24 24"><path d="M16 16l5 5M4 10a6.500 6.500 0 1 0 13 0a6.500 6.500 0 1 0-13 0" /></svg></button>
    <button class="empty" :disabled="busy || next < 0" :title="next < 0 ? 'Every frame has labels' : 'Go to frame ' + frames[next].frame" @click="go(next)">
      {{ left ? `Next empty (${left})` : 'No empty frames' }}
    </button>
    <div v-if="finding" ref="finder" class="finder" role="dialog" aria-label="Find a frame">
      <input ref="query" v-model.trim="text" aria-label="Frame number or name" :placeholder="named ? 'Frame number or file name' : 'Frame number'" @keydown.enter.prevent="found[0] && choose(found[0].n)" />
      <select v-model="only" aria-label="Show frames"><option value="">All frames</option><option v-for="(name, key) in FILTERS" :key="key" :value="key">{{ name }}</option></select>
      <div class="found">
        <button v-for="f in found.slice(0, 100)" :key="f.n" :aria-current="f.n === index" @click="choose(f.n)"><i :data-state="f.state"></i>{{ f.frame }} <span>{{ f.name }}</span><small>{{ f.issue ? 'issue' : TEXT[f.state] }}</small></button>
        <p v-if="!found.length">No frame matches.</p>
      </div>
    </div>
  </section>
</template>
<script setup lang="ts">
/** Moves between the frames of a task, like the player of CVAT. The colour shows which frames have labels, unsaved changes or issues. */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { playing } from './autosave';
import { usingTab } from './commands';
import { SPEEDS, settings } from './settings';

export type FrameState = 'labeled' | 'empty' | 'unsaved' | 'loading';
const TEXT: Record<FrameState, string> = { labeled: 'labeled', empty: 'empty', unsaved: 'not saved yet', loading: 'loading' };
const FILTERS: Record<string, string> = { empty: 'Empty', labeled: 'Labeled', unsaved: 'Not saved yet', issue: 'With issues' };
const props = defineProps<{ frames: { frame: number; state: FrameState; issue?: boolean; name?: string }[]; index: number; busy?: boolean; loading?: boolean }>();
const emit = defineEmits<{ (e: 'go', index: number): void }>();

const aim = ref(-1), finding = ref(false), text = ref(''), only = ref(''), hover = ref('');
const field = ref<HTMLInputElement>(), query = ref<HTMLInputElement>(), finder = ref<HTMLElement>(), slider = ref<HTMLInputElement>(), opener = ref<HTMLButtonElement>();
const shown = computed(() => (aim.value < 0 ? props.index : aim.value));
const last = computed(() => props.frames[props.frames.length - 1]);
const named = computed(() => props.frames.some((f) => f.name));
const blank = (f?: { state: FrameState }) => f?.state === 'empty';
const left = computed(() => props.frames.filter(blank).length);
/** The next frame without labels after this one, and from the start again at the end */
const next = computed(() => {
  const count = props.frames.length;
  for (let n = 1; n < count; n++) if (blank(props.frames[(props.index + n) % count])) return (props.index + n) % count;
  return -1;
});
const found = computed(() =>
  props.frames.map((f, n) => ({ ...f, n })).filter((f) =>
    (!only.value || (only.value === 'issue' ? f.issue : f.state === only.value)) &&
    (!text.value || String(f.frame).includes(text.value) || f.name?.toLowerCase().includes(text.value.toLowerCase()))));

const clamp = (n: number) => Math.max(0, Math.min(props.frames.length - 1, n));
function go(n: number) {
  stop();
  if (!props.busy && clamp(n) !== props.index) emit('go', clamp(n));
}
const buttons = computed(() => {
  const first = props.busy || props.index < 1, end = props.busy || props.index >= props.frames.length - 1;
  return [
    { id: 'first', name: 'First frame', key: 'Home', icon: 'M6 5v14M19 5l-9 7 9 7Z', off: first, run: () => go(0) },
    { id: 'back', name: `Back ${settings.step} frames`, key: 'Shift+←', icon: 'M12 5l-8 7 8 7ZM21 5l-8 7 8 7Z', off: first, run: () => go(props.index - settings.step) },
    { id: 'prev', name: 'Previous frame', key: '←', icon: 'M16 5l-9 7 9 7Z', off: first, run: () => go(props.index - 1) },
    playing.value
      ? { id: 'play', name: 'Pause', key: 'Shift+Space', icon: 'M8 5v14M16 5v14', off: false, run: stop }
      : { id: 'play', name: 'Play', key: 'Shift+Space', icon: 'M6 4l14 8-14 8Z', off: end, run: play },
    { id: 'next', name: 'Next frame', key: '→', icon: 'M8 5l9 7-9 7Z', off: end, run: () => go(props.index + 1) },
    { id: 'forward', name: `Forward ${settings.step} frames`, key: 'Shift+→', icon: 'M12 5l8 7-8 7ZM3 5l8 7-8 7Z', off: end, run: () => go(props.index + settings.step) },
    { id: 'last', name: 'Last frame', key: 'End', icon: 'M18 5v14M5 5l9 7-9 7Z', off: end, run: () => go(props.frames.length - 1) },
  ];
});

let timer = 0, target = -1, waited = 0;
function stop() {
  playing.value = false;
  window.clearTimeout(timer);
}
/** Shows one frame after the other. It waits for a slow frame, so none is skipped. */
function play() {
  playing.value = true;
  target = props.index;
  step();
}
function step() {
  if (props.index !== target || props.busy || props.loading) {
    if (++waited > 100) return stop();
    timer = window.setTimeout(step, 100);
    return;
  }
  waited = 0;
  if (props.index >= props.frames.length - 1) return stop();
  target = props.index + 1;
  emit('go', target);
  timer = window.setTimeout(step, SPEEDS[settings.speed]);
}

function look(e: MouseEvent) {
  const box = (e.target as HTMLElement).getBoundingClientRect();
  const f = props.frames[clamp(Math.floor(((e.clientX - box.left) / box.width) * props.frames.length))];
  hover.value = tell(f);
}
/** The state of a frame in words, because the colour of the strip is not enough */
function tell(f?: { frame: number; state: FrameState; issue?: boolean }) {
  return f ? `Frame ${f.frame}, ${TEXT[f.state]}${f.issue ? ', has an issue' : ''}` : '';
}
/** After the mouse the strip gives up the focus, so that the keys of the editor work again. With the keyboard it keeps it,
    also when it was switched off while the frame loaded. */
let byKey = false, back = false;
function slide(e: any) {
  const n = +e.target.value;
  aim.value = -1;
  if (!byKey) e.target.blur();
  go(n);
  back = byKey;
}
watch(() => props.busy, (busy) => {
  if (busy || !back) return;
  back = false;
  if (document.activeElement === document.body) slider.value?.focus();
}, { flush: 'post' });
function jump(e: any) {
  const typed = e.target.value, want = Number(typed);
  const at = props.frames.reduce((best, f, n) => (Math.abs(f.frame - want) < Math.abs(props.frames[best].frame - want) ? n : best), 0);
  e.target.value = props.frames[typed === '' ? props.index : at].frame;
  if (typed !== '') go(at);
}
async function open() {
  finding.value = !finding.value;
  if (!finding.value) return;
  stop();
  text.value = '';
  await nextTick();
  query.value?.focus();
}
function choose(n: number) {
  finding.value = false;
  if (usingTab()) opener.value?.focus();
  go(n);
}
function keys(e: KeyboardEvent) {
  if (e.target !== slider.value) back = false;
  if (finding.value && e.key === 'Escape') {
    finding.value = false;
    if (usingTab()) opener.value?.focus();
    e.stopImmediatePropagation();
    return;
  }
  if (e.isComposing || e.ctrlKey || e.metaKey || e.altKey || (e.target as HTMLElement)?.closest('input,textarea,select,[contenteditable=true]')) return;
  const run: Record<string, () => void> = e.shiftKey
    ? { ArrowLeft: () => go(props.index - settings.step), ArrowRight: () => go(props.index + settings.step), ' ': () => (playing.value ? stop() : play()) }
    : { Home: () => go(0), End: () => go(props.frames.length - 1), '`': () => field.value?.focus() };
  if (!run[e.key]) return;
  e.preventDefault();
  e.stopImmediatePropagation();
  run[e.key]();
}
const away = (e: Event) => {
  back = false;
  if (finding.value && !finder.value?.contains(e.target as Node) && !(e.target as HTMLElement).closest?.('.vam-frames .icon')) finding.value = false;
};
onMounted(() => {
  window.addEventListener('keydown', keys, true);
  window.addEventListener('pointerdown', away, true);
});
onBeforeUnmount(() => {
  stop();
  window.removeEventListener('keydown', keys, true);
  window.removeEventListener('pointerdown', away, true);
});
</script>
<style>
.vam-frames { position: relative; display: flex; align-items: center; gap: 12px; height: 40px; padding: 0 12px; box-sizing: border-box; background: #1e1f22; color: #fff; font: 14px/1.4 -apple-system, 'Segoe UI', Arial, sans-serif; }
.vam-frames button { color: inherit; font: inherit; cursor: pointer; }
.vam-frames svg { display: block; width: 18px; height: 18px; fill: currentColor; stroke: currentColor; stroke-width: 1.8; stroke-linejoin: round; stroke-linecap: round; }
.vam-frames .icon svg, .vam-frames .start svg { fill: none; }
.vam-frames .start { padding-right: 10px; border-right: 1px solid #55545b; }
.vam-frames .buttons { display: flex; flex: none; gap: 2px; }
.vam-frames .buttons button, .vam-frames .icon { flex: none; width: 30px; height: 30px; padding: 6px; border: 0; border-radius: 6px; background: transparent; transition: background-color .15s; }
.vam-frames .track { position: relative; display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); flex: 1; min-width: 80px; height: 14px; border-radius: 4px; overflow: visible; }
.vam-frames .track span { position: relative; background: #6e6e78; box-shadow: inset -1px 0 #1e1f22; }
.vam-frames .track span[data-state='labeled'] { background: #49c06a; }
/* Stripes, so that the state does not hang on the colour alone */
.vam-frames [data-state='unsaved'][data-state] { background: repeating-linear-gradient(135deg, #fcb17a 0 3px, #7a4a22 3px 5px); }
.vam-frames [data-state='loading'][data-state] { background: repeating-linear-gradient(90deg, #8e8e98 0 2px, #1e1f22 2px 4px); }
.vam-frames .track span.on { outline: 2px solid #fff; outline-offset: 1px; z-index: 1; border-radius: 2px; }
.vam-frames .track span.issue::after { content: ''; position: absolute; top: -7px; left: calc(50% - 3px); width: 6px; height: 6px; border-radius: 50%; background: #ff5656; }
.vam-frames .track input { position: absolute; inset: -8px 0; z-index: 2; width: 100%; height: 30px; margin: 0; opacity: 0; cursor: pointer; }
.vam-frames .track:focus-within { outline: 2px solid #ffce76; outline-offset: 5px; }
.vam-frames .number { flex: none; color: #bec1ca; white-space: nowrap; }
.vam-frames .number input, .vam-frames .finder input, .vam-frames .finder select { height: 30px; padding: 0 6px; border: 1px solid #8e8e98; border-radius: 4px; background: #2b2a2e; color: #fff; font: inherit; box-sizing: border-box; }
.vam-frames .number input { width: 58px; text-align: center; appearance: textfield; -moz-appearance: textfield; }
.vam-frames .number input::-webkit-inner-spin-button { display: none; }
.vam-frames .empty { flex: none; height: 30px; padding: 0 12px; border: 0; border-radius: 6px; background: #3a393e; }
.vam-frames .finder { position: absolute; top: 42px; right: 12px; z-index: 60; display: grid; gap: 8px; width: 270px; padding: 12px; border: 1px solid #57575c; border-radius: 6px; background: #2b2a2e; box-shadow: 0 12px 40px #0007; }
.vam-frames .found { max-height: 260px; overflow: auto; }
.vam-frames .found button { display: flex; align-items: center; gap: 8px; width: 100%; padding: 6px 8px; border: 0; border-radius: 4px; background: transparent; text-align: left; }
.vam-frames .found button[aria-current='true'] { background: #57ccef33; }
.vam-frames .found span { flex: 1; min-width: 0; overflow: hidden; color: #bec1ca; text-overflow: ellipsis; white-space: nowrap; }
.vam-frames .found small, .vam-frames .found p { margin: 0; color: #bec1ca; }
.vam-frames .found i { width: 9px; height: 9px; border-radius: 2px; background: #6e6e78; }
.vam-frames .found i[data-state='labeled'] { background: #49c06a; }
.vam-frames button:hover:enabled { filter: brightness(1.25); }
.vam-frames .buttons button:hover:enabled, .vam-frames .icon:hover, .vam-frames .found button:hover { background: #3a393e; }
.vam-frames button:disabled { opacity: .4; cursor: default; }
.vam-frames button:focus-visible, .vam-frames .number input:focus-visible { outline: 2px solid #ffce76 !important; }
@media (max-width: 760px) { .vam-frames { gap: 6px; padding: 0 6px; } .vam-frames .empty, .vam-frames [data-go='first'], .vam-frames [data-go='back'], .vam-frames [data-go='forward'], .vam-frames [data-go='last'] { display: none; } }
</style>
