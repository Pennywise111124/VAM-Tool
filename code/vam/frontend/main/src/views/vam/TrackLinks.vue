<template>
  <section class="panel track-links" aria-label="Track links">
    <div class="work-row">
      <div>
        <h2>Track links</h2>
        <small>Link the same object across tasks. Labels stay unchanged.</small>
      </div>
      <button type="button" :disabled="loading || saving" @click="load()">Refresh pairs</button>
    </div>
    <div v-if="pairs.length" class="pairs" role="group" aria-label="Adjacent tasks">
      <button v-for="row in pairs" :key="row.left.task_id + '-' + row.right.task_id"
        type="button" :aria-pressed="active === row" :disabled="saving" @click="load(row)">
        <span>{{ row.source_key || 'Sequence #' + row.sequence_id }} · {{ KINDS[row.kind] || row.kind }}</span>
        <span>{{ range(row.left) }} → {{ range(row.right) }}</span>
        <small>{{ STATES[row.left.state] || row.left.state }} → {{ STATES[row.right.state] || row.right.state }} · {{ row.linked }} linked</small>
      </button>
    </div>
    <p v-else-if="!loading && !warning">No adjacent tasks. Tasks need the same label type, the same sequence and consecutive frames.</p>
    <p v-if="warning" class="notice warn" role="alert">{{ warning }}</p>
    <p v-if="loading || saving" role="status">{{ saving ? 'Saving…' : 'Loading…' }}</p>
    <button v-else-if="active && !pair" type="button" @click="load(active)">Reload pair</button>

    <template v-if="pair">
      <div role="status">
        <h3>Unlinked at the boundary</h3>
        <p v-for="side in sides" :key="side">
          #{{ pair[side].task_id }} · Frame {{ pair[side].frame }} ·
          <strong>{{ available[side].filter(atEdge).length }} unlinked</strong>
        </p>
      </div>
      <fieldset v-if="pair.suggestions.length" :disabled="saving" aria-label="Suggestions">
        <h3>Suggestions</h3>
        <small>Review the selected tracks before linking.</small>
        <div v-for="(item, i) in pair.suggestions" :key="i" class="actions entry">
          <input v-model="selected" type="checkbox" :value="i"
            :aria-label="'Link ' + item.left_track + ' to ' + item.right_track" />
          <Track side="left" :id="item.left_track" /> →
          <Track side="right" :id="item.right_track" />
          <small v-if="item.distance_m != null">{{ item.distance_m }} m</small>
          <small v-else-if="item.overlap != null">{{ Math.round(item.overlap * 1000) / 10 }}% overlap</small>
        </div>
        <p v-if="duplicate" role="alert">Select only one match per track.</p>
        <button type="button" class="primary" :disabled="!selected.length || duplicate" @click="save(matches)">Link selected</button>
      </fieldset>

      <fieldset :disabled="saving" aria-label="Manual link">
        <h3>Link manually</h3>
        <div class="actions">
          <div v-for="side in sides" :key="side" class="picker">
            <label>Task #{{ pair[side].task_id }}
              <select v-model="choice[side]" :disabled="!options[side].length" @change="side === 'left' && (choice.right = '')">
                <option value="">{{ options[side].length ? 'Select a track' : side === 'right' && !choice.left ? 'Select a left track first' : 'No available tracks' }}</option>
                <option v-for="t in options[side]" :key="t.track" :value="t.track">
                  {{ t.track }} · {{ t.class }}{{ t.at_edge ? ' · At boundary' : '' }}
                </option>
              </select>
            </label>
            <Track v-if="choice[side]" :side="side" :id="choice[side]" />
          </div>
          <button type="button" :disabled="!choice.left || !choice.right"
            @click="save([{ left_track: choice.left, right_track: choice.right }])">Link tracks</button>
        </div>
      </fieldset>

      <div>
        <h3>Linked tracks ({{ pair.links.length }})</h3>
        <div v-for="link in pair.links" :key="link.link_id" class="work-row entry">
          <div>
            <div class="actions">
              <Track side="left" :id="link.left_track" /> →
              <Track side="right" :id="link.right_track" />
            </div>
            <small>{{ link.created_by_name || '#' + link.created_by }} · {{ localTime(link.created_at) }}</small>
            <strong v-if="link.problem" class="danger">{{ link.problem === 'missing' ? 'A track is missing.' : 'Track classes differ.' }}</strong>
          </div>
          <button type="button" class="danger" :disabled="saving"
            :aria-label="'Unlink ' + link.left_track + ' from ' + link.right_track" @click="remove(link)">Unlink</button>
        </div>
      </div>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, h, ref, watch } from 'vue';
import { vam, vamMessage } from '../../../../shared/vam';
import { editorUrl } from '../../../../shared/work';
import { KINDS, STATES, localTime } from './names';

type Task = { task_id: number; first_idx: number; last_idx: number; state: string };
type Row = { sequence_id: number; source_key: string; kind: string; left: Task; right: Task; linked: number };
type ObjectTrack = { track: string; class: string; at_edge: boolean; label_id: string; camera: string | null };
type Boundary = { task_id: number; frame: number; tracks: ObjectTrack[] };
type Match = { left_track: string; right_track: string };
type Link = Match & { link_id: number; created_by: number; created_by_name: string; created_at: string; problem: 'missing' | 'class' | null };
type Pair = { kind: string; left: Boundary; right: Boundary; links: Link[];
  suggestions: (Match & { distance_m?: number | null; overlap?: number | null })[] };

const props = defineProps<{ projectId: number }>();
const path = computed(() => `/projects/${props.projectId}/track-links`);
const sides = ['left', 'right'] as const;
type Side = typeof sides[number];
const pairs = ref<Row[]>([]);
const active = ref<Row>();
const pair = ref<Pair>();
const loading = ref(false);
const saving = ref(false);
const warning = ref('');
const selected = ref<number[]>([]);
const choice = ref({ left: '', right: '' });
const range = (t: Task) => `#${t.task_id} frames ${t.first_idx}–${t.last_idx}`;
const atEdge = (t: ObjectTrack) => t.at_edge;

function free(side: Side) {
  const data = pair.value!;
  const used = new Set(data.links.map(link => link[`${side}_track` as const]));
  return data[side].tracks.filter(t => !used.has(t.track))
    .sort((a, b) => Number(b.at_edge) - Number(a.at_edge));
}
const available = computed(() => ({ left: free('left'), right: free('right') }));
const options = computed(() => {
  const { left, right } = available.value;
  const source = left.find(t => t.track === choice.value.left);
  return { left, right: right.filter(t => t.class === source?.class) };
});
const matches = computed(() => selected.value.map(i => {
  const { left_track, right_track } = pair.value!.suggestions[i];
  return { left_track, right_track };
}));
const duplicate = computed(() => sides.some(side =>
  new Set(matches.value.map(m => m[`${side}_track` as const])).size !== matches.value.length));

function Track({ side, id }: { side: Side; id: string }) {
  const data = pair.value!;
  const { task_id, frame, tracks } = data[side];
  const t = tracks.find(item => item.track === id);
  if (!t) return h('span', id + ' (missing)');
  const href = editorUrl({ kind: data.kind, task_id }) + `&frame=${frame}&label=${encodeURIComponent(t.label_id)}`
    + (t.camera != null ? '&camera=' + encodeURIComponent(t.camera) : '');
  return h('a', { href, target: '_blank', rel: 'noopener',
    'aria-label': `${id} · ${t.class} · Task #${task_id}, frame ${frame}. Open in a new tab.` }, id + ' · ' + t.class);
}

let request = 0;
function show(row: Row, data: Pair) {
  pair.value = data;
  row.linked = data.links.length;
  selected.value = data.suggestions.map((_, i) => i);
  choice.value = { left: '', right: '' };
}

async function load(row?: Row, message = '') {
  const current = ++request;
  loading.value = true;
  warning.value = message;
  active.value = row;
  pair.value = undefined;
  try {
    if (!row) {
      pairs.value = [];
      const rows = await vam<Row[]>('GET', path.value);
      if (current === request) pairs.value = rows;
    } else {
      const query = `?left=${row.left.task_id}&right=${row.right.task_id}`;
      const data = await vam<Pair>('GET', path.value + '/pair' + query);
      if (current === request) show(row, data);
    }
  } catch (e) {
    if (current === request) warning.value = (message + ' ' + vamMessage(e)).trim();
  } finally {
    if (current === request) loading.value = false;
  }
}

watch(() => props.projectId, () => {
  saving.value = false;
  load();
}, { immediate: true });

function remove(link: Link) {
  if (window.confirm(`Unlink ${link.left_track} from ${link.right_track}?`)) save([], link.link_id);
}

async function save(links: Match[], removeId?: number) {
  const row = active.value;
  if (!row || !pair.value || saving.value) return;
  const current = request;
  saving.value = true;
  warning.value = '';
  try {
    const data = removeId == null
      ? await vam<Pair>('POST', path.value, { left_task: row.left.task_id, right_task: row.right.task_id, links })
      : await vam<Pair>('POST', path.value + '/' + removeId + '/remove');
    if (current === request) show(row, data);
  } catch (e: any) {
    if (current !== request) return;
    if (e.uncertain || e.status === 409) {
      saving.value = false;
      await load(row, e.uncertain ? 'Save not confirmed. Check the linked tracks.' : 'Tracks changed. Nothing was saved. Review the list.');
    } else warning.value = vamMessage(e);
  } finally {
    if (current === request) saving.value = false;
  }
}
</script>

<style scoped>
.pairs { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 320px), 1fr)); gap: 8px; }
.track-links .pairs button { display: grid; justify-content: stretch; text-align: left; white-space: normal; padding: 10px 12px; }
.pairs button[aria-pressed=true] { box-shadow: inset 0 0 0 2px var(--teal); }
.entry { border-top: 1px solid var(--line); padding: 10px 0; }
.track-links fieldset { margin-top: 16px; min-width: 0; }
.track-links h3 { margin-bottom: 6px; }
.picker { flex: 1 1 210px; min-width: 0; }
.picker select { display: block; width: 100%; }
.track-links :deep(a) { color: var(--teal); text-decoration: underline; overflow-wrap: anywhere; }
</style>
