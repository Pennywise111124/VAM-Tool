<template>
  <Teleport to="body">
    <section v-if="settingsOpen" ref="box" class="vam-settings" role="dialog" aria-label="Settings" tabindex="-1" :style="spot && { left: spot[0] + 'px', top: spot[1] + 'px', right: 'auto' }" @pointerup="release">
      <header @pointerdown="grab"><strong>Settings</strong><button aria-label="Close" title="Close (Esc)" @click="settingsOpen = false">×</button></header>
      <div class="list">
        <h4>Saving</h4>
        <label class="line"><span>Save automatically<small>Labels are also saved when you change frames</small></span><input type="checkbox" role="switch" data-set="autosave" v-model="settings.autosave" /></label>
        <label class="line" :class="{ off: !settings.autosave }"><span>Save every</span><input type="number" min="1" max="60" data-set="minutes" :disabled="!settings.autosave" :value="settings.minutes" @change="number('minutes', $event)" /><i>min</i></label>
        <h4>Frames</h4>
        <label class="line"><span>Frame step<small>Frames skipped by Shift + ← and Shift + →</small></span><input type="number" min="2" max="100" data-set="step" :value="settings.step" @change="number('step', $event)" /></label>
        <label class="line"><span>Play speed</span><select data-set="speed" v-model="settings.speed"><option v-for="(ms, name) in SPEEDS" :key="name" :value="name">{{ name }}</option></select></label>
        <label class="line"><span>Keep the zoom when changing frames</span><input type="checkbox" role="switch" data-set="keepZoom" v-model="settings.keepZoom" /></label>
        <h4>Text on objects</h4>
        <slot name="text" />
        <div class="line" role="group" aria-label="Content of the text"><span>Content</span>
          <button v-for="(name, key) in texts" :key="key" type="button" class="part" :data-text="key" :aria-pressed="settings.text.includes(key)" @click="part(key)">{{ name }}</button></div>
        <label class="line"><span>Text size</span><input type="range" min="8" max="20" data-set="textSize" v-model.number="settings.textSize" /><i>{{ settings.textSize }} px</i></label>
        <template v-if="kind !== 'box3d'">
          <h4>Image and objects</h4>
          <label class="line"><span>Saturation</span><input type="range" min="-100" max="100" data-set="saturation" v-model.number="settings.saturation" /><i>{{ settings.saturation }}</i></label>
          <template v-if="kind === 'box2d'">
            <label class="line"><span>Fill of other objects</span><input type="range" min="0" max="80" step="5" data-set="fillOthers" v-model.number="settings.fillOthers" /><i>{{ settings.fillOthers }}%</i></label>
            <label class="line"><span>Size of the points on a shape</span><input type="range" min="2" max="10" data-set="pointSize" v-model.number="settings.pointSize" /><i>{{ settings.pointSize }}</i></label>
          </template>
        </template>
      </div>
      <footer><span>Changes apply at once and stay on this computer</span><button data-set="reset" @click="resetSettings">Reset</button></footer>
    </section>
  </Teleport>
</template>
<script setup lang="ts">
/** Settings that the tool column does not have. The window does not dim the page, so every change is seen at once. */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { type EditorKind, usingTab } from './commands';
import { SPEEDS, Settings, TEXTS, limited, resetSettings, settings, settingsOpen } from './settings';

const props = defineProps<{ kind: EditorKind }>();
const box = ref<HTMLElement>(), spot = ref<[number, number]>();
/** A mask has no width and height that somebody would read. */
const texts = computed(() => Object.fromEntries(Object.entries(TEXTS).filter(([key]) => key !== 'size' || props.kind !== 'mask2d')) as typeof TEXTS);

function number(key: 'minutes' | 'step', e: Event) {
  const field = e.target as HTMLInputElement;
  const value = parseFloat(field.value);
  if (Number.isFinite(value)) settings[key] = limited(key, value);
  field.value = String(settings[key]);
}
function part(key: Settings['text'][number]) {
  const chosen = settings.text.includes(key) ? settings.text.filter((e) => e !== key) : [...settings.text, key];
  settings.text = (Object.keys(TEXTS) as Settings['text']).filter((e) => chosen.includes(e));
}
/** After a click the keys of the tools work again, and Esc still closes the window. */
function release(e: PointerEvent) {
  const target = e.target as HTMLElement;
  if (target.closest('label') && !target.closest('input[type=number],select')) window.setTimeout(() => {
    const now = document.activeElement as HTMLElement;
    if (box.value?.contains(now) && now.matches('input[type=range],input[type=checkbox]')) box.value.focus();
  });
}
function grab(e: PointerEvent) {
  if (e.button || (e.target as HTMLElement).closest('button') || !box.value) return;
  const { left, top, width } = box.value.getBoundingClientRect();
  const [x, y] = [e.clientX - left, e.clientY - top];
  const move = (to: PointerEvent) =>
    (spot.value = [Math.max(8 - width / 2, Math.min(innerWidth - width / 2, to.clientX - x)), Math.max(0, Math.min(innerHeight - 48, to.clientY - y))]);
  const end = () => {
    window.removeEventListener('pointermove', move);
    window.removeEventListener('pointerup', end);
    window.removeEventListener('pointercancel', end);
  };
  window.addEventListener('pointermove', move);
  window.addEventListener('pointerup', end);
  window.addEventListener('pointercancel', end);
}
function keys(e: KeyboardEvent) {
  if (e.isComposing || document.querySelector('.ant-modal-confirm,.vam-keys')) return;
  const close = e.key === 'Escape' && settingsOpen.value && box.value?.contains(document.activeElement);
  if (!close && (e.key !== 'F2' || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey)) return;
  e.preventDefault();
  e.stopImmediatePropagation();
  settingsOpen.value = !settingsOpen.value;
}
let before: HTMLElement | null = null;
watch(settingsOpen, async (open) => {
  // Closed from inside, the focus goes back to what opened the window.
  const inside = !open && box.value?.contains(document.activeElement);
  if (open) before = document.activeElement as HTMLElement;
  spot.value = undefined;
  await nextTick();
  if (open) box.value?.focus();
  else if (inside && usingTab() && before?.isConnected) before.focus();
});
onMounted(() => window.addEventListener('keydown', keys, true));
onBeforeUnmount(() => window.removeEventListener('keydown', keys, true));
</script>
<style>
.vam-settings { position: fixed; z-index: 950; top: 62px; right: 12px; display: flex; flex-direction: column; box-sizing: border-box; width: 420px; max-width: calc(100vw - 24px); max-height: calc(100vh - 78px); border: 1px solid #57575c; border-radius: 12px; background: #2b2a2e; color: #fff; font: 14px/1.4 -apple-system, 'Segoe UI', Arial, sans-serif; text-align: left; box-shadow: 0 18px 60px #000a; }
.vam-settings:focus { outline: 0; }
.vam-settings header { display: flex; align-items: center; justify-content: space-between; padding: 12px 12px 4px 18px; font-size: 17px; cursor: move; touch-action: none; user-select: none; }
.vam-settings header button { width: 32px; height: 32px; padding: 0; border: 0; border-radius: 8px; background: transparent; color: #bec1ca; font-size: 21px; line-height: 1; cursor: pointer; }
.vam-settings .list { overflow: auto; padding: 0 18px 14px; scrollbar-width: thin; scrollbar-color: #57575c transparent; }
.vam-settings h4 { margin: 12px 0 6px; color: #bec1ca; font-size: 12px; font-weight: 600; }
.vam-settings .line { display: flex; align-items: center; gap: 8px; box-sizing: border-box; min-height: 40px; margin: 0; padding: 6px 12px; border-top: 1px solid #47464c; background: #36353a; }
.vam-settings h4 + .line { border-top: 0; border-radius: 10px 10px 0 0; }
.vam-settings .line:last-child, .vam-settings .line.end { border-radius: 0 0 10px 10px; }
.vam-settings .line:has(+ h4) { border-radius: 0 0 10px 10px; }
.vam-settings .line > span { flex: 1; }
.vam-settings .line.off { color: #96979f; }
.vam-settings small { display: block; color: #a9abb3; font-size: 12px; }
.vam-settings .line > i { min-width: 40px; color: #bec1ca; font-style: normal; text-align: right; font-variant-numeric: tabular-nums; }
.vam-settings input[type='number'] + i { min-width: 0; }
.vam-settings input[type='number'], .vam-settings select { box-sizing: border-box; height: 28px; padding: 0 8px; border: 1px solid #8e8e98; border-radius: 6px; background: #1e1f22; color: #fff; font: inherit; }
.vam-settings input[type='number'] { width: 62px; text-align: center; }
.vam-settings input[type='range'] { width: 140px; margin: 0; accent-color: #57ccef; }
.vam-settings input[role='switch'] { flex: none; position: relative; width: 38px; height: 22px; margin: 0; border-radius: 11px; background: #5b5a61; appearance: none; cursor: pointer; transition: background-color .15s; }
.vam-settings input[role='switch']::after { content: ''; position: absolute; top: 2px; left: 2px; width: 18px; height: 18px; border-radius: 50%; background: #fff; transition: transform .15s; }
.vam-settings input[role='switch']:checked { background: #2f9be0; }
.vam-settings input[role='switch']:checked::after { transform: translateX(16px); }
.vam-settings .part { padding: 3px 9px; border: 0; border-radius: 7px; background: #1e1f22; color: #bec1ca; font: inherit; cursor: pointer; }
.vam-settings .part[aria-pressed='true'] { background: #57ccef; color: #10222b; }
.vam-settings footer { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 18px; border-top: 1px solid #47464c; color: #a9abb3; font-size: 12px; }
.vam-settings footer button { padding: 5px 12px; border: 1px solid #57575c; border-radius: 7px; background: transparent; color: #fff; font-size: 13px; cursor: pointer; }
.vam-settings header button:hover, .vam-settings footer button:hover { background: #4a494f; }
.vam-settings :is(button, input, select):focus-visible { outline: 2px solid #ffce76; outline-offset: 1px; }
@media (prefers-reduced-motion: reduce) { .vam-settings input[role='switch'], .vam-settings input[role='switch']::after { transition: none; } }
</style>
