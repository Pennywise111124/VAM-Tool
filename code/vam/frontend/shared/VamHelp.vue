<template>
  <Teleport to="body">
    <div class="vam-keys" @click.self="$emit('close')" @keydown.tab.prevent="closer?.focus()">
      <section tabindex="-1" role="dialog" aria-modal="true" aria-label="Keyboard shortcuts">
        <header>
          <h2>Keyboard shortcuts</h2>
          <p>Press <kbd>?</kbd> to open or close this window.</p>
          <button ref="closer" aria-label="Close" @click="$emit('close')">×</button>
        </header>
        <div v-if="kind !== 'mask2d'" class="modes">
          <p><b>Track</b> One object that you follow across frames. It keeps the same number and is on every frame until you mark it as outside. Change it on a frame to make a keyframe.</p>
          <p><b>Shape</b> A label on this frame only.</p>
        </div>
        <div class="cards">
          <article v-for="g in groups" :key="g.title">
            <h3>{{ g.title }}</h3>
            <div v-for="r in g.rows" :key="r.text" class="row">
              <svg v-if="r.tool" viewBox="0 0 24 24" aria-hidden="true"><path :d="icons[r.tool]" /></svg>
              <span class="what">{{ r.text }}<small v-if="r.tool && USES[r.tool]">{{ USES[r.tool] }}</small></span>
              <span class="combo"><template v-for="(c, n) in r.keys" :key="c"><i v-if="n">or</i><kbd v-for="k in caps(c)" :key="k">{{ k }}</kbd></template></span>
            </div>
          </article>
        </div>
      </section>
    </div>
  </Teleport>
</template>
<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { EditorKind, USES, caps, helpOf, usingTab } from './commands';
import { icons } from './icons';

const props = defineProps<{ kind: EditorKind }>();
defineEmits<{ (e: 'close'): void }>();
const groups = helpOf(props.kind);
const closer = ref<HTMLButtonElement>();
/** Close is the only control here, so Tab stays on it. After closing, the focus goes back to where it was. */
const before = document.activeElement as HTMLElement | null;
onMounted(() => closer.value?.focus());
onBeforeUnmount(() => usingTab() && before?.isConnected && before.focus());
</script>
<style>
.vam-keys { position: fixed; inset: 0; z-index: 13000; display: grid; place-items: center; padding: 20px; background: #071320b8; font: 14px/1.45 'Segoe UI', sans-serif; }
.vam-keys section:focus { outline: 0; }
.vam-keys section { width: min(1040px, 100%); max-height: 100%; overflow: auto; box-sizing: border-box; padding: 22px 26px 26px; border-radius: 14px; background: #f5f9fb; color: #17354c; box-shadow: 0 20px 70px #0008; }
.vam-keys header { display: flex; align-items: baseline; gap: 16px; }
.vam-keys h2 { margin: 0; color: inherit; font-size: 21px; font-weight: 650; }
.vam-keys header p { flex: 1; margin: 0; color: #486377; }
.vam-keys header button { align-self: center; width: 34px; height: 34px; border: 0; border-radius: 8px; background: #e0eaf0; color: inherit; font-size: 21px; line-height: 1; cursor: pointer; }
.vam-keys header button:hover { background: #cbdce6; }
.vam-keys header button:focus-visible { outline: 2px solid #087568; }
.vam-keys .modes { display: grid; grid-template-columns: 3fr 2fr; gap: 12px; margin-top: 14px; }
.vam-keys .modes p { margin: 0; padding: 10px 14px; border-radius: 9px; background: #dff3ee; }
.vam-keys .modes b { margin-right: 6px; color: #086354; }
.vam-keys .cards { columns: 3 280px; column-gap: 14px; margin-top: 14px; }
.vam-keys article { break-inside: avoid; margin-bottom: 14px; padding: 12px 16px; border: 1px solid #d5e2ea; border-radius: 11px; background: #fff; }
.vam-keys h3 { margin: 0 0 6px; color: #086354; font-size: 15px; font-weight: 650; }
.vam-keys .row { display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 31px; border-top: 1px solid #edf2f5; }
.vam-keys .row svg { flex: none; width: 20px; height: 20px; fill: none; stroke: #086354; stroke-width: 1.7; stroke-linejoin: round; stroke-linecap: round; }
.vam-keys .what { flex: 1; padding: 5px 0; }
.vam-keys .what small { display: block; color: #5b7485; font-size: 12.5px; }
.vam-keys .combo { display: flex; flex: none; align-items: center; gap: 4px; }
.vam-keys i { color: #5b7485; font-size: 12px; font-style: normal; }
.vam-keys kbd { min-width: 24px; box-sizing: border-box; padding: 2px 7px; border: 1px solid #b8cad6; border-bottom-width: 3px; border-radius: 6px; background: #f8fbfd; color: #17354c; font: 600 12px/17px 'Segoe UI', sans-serif; text-align: center; box-shadow: none; }
@media (max-width: 700px) { .vam-keys .modes { grid-template-columns: 1fr; } }
</style>
