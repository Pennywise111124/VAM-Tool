<template>
  <div class="labels-editor">
    <div v-if="!tags" class="label-tabs" role="tablist" aria-label="Labels">
      <button type="button" role="tab" :aria-selected="mode === 'raw'" @click="show('raw')">Raw</button>
      <button type="button" role="tab" :aria-selected="mode === 'constructor'" @click="show('constructor')">Constructor</button>
    </div>
    <div class="label-frame" role="tabpanel" :aria-label="mode === 'raw' ? 'Raw' : 'Constructor'">
      <p v-if="affects && (mode === 'raw' || editing)" class="notice warn" role="status">Saving here changes the classes of the whole project: all {{ affects }} existing {{ affects === 1 ? 'task' : 'tasks' }}, not only the ones you create now.</p>
      <template v-if="mode === 'raw'">
        <textarea v-model="text" class="label-json" rows="14" spellcheck="false" aria-label="Labels as JSON"></textarea>
        <small>Same JSON as the Raw tab of CVAT. Paste it here, or copy it from here into CVAT.</small>
        <div v-if="reading" class="label-summary">
          <div v-if="reading.errors.length" role="alert">
            <strong>Nothing can be saved until this is fixed</strong>
            <ul>
              <li v-for="(error, i) in reading.errors" :key="i">{{ error }}</li>
            </ul>
          </div>
          <p v-else-if="!reading.plans.length">No changes.</p>
          <template v-else>
            <h3>Changes for the whole project</h3>
            <div v-for="p in reading.plans" :key="p.key" class="label-plan">
              <strong class="label-name" :style="{ '--class': p.color }">{{ p.name }}</strong>
              <p v-for="item in p.added" :key="'add-' + item"><strong>Add</strong> {{ item }}</p>
              <p v-for="item in p.changed" :key="'change-' + item"><strong>Change</strong> {{ item }}</p>
              <small v-for="item in p.kept" :key="'keep-' + item"><strong>Kept, not in the JSON</strong> {{ item }}</small>
            </div>
          </template>
          <small v-if="reading.ignored.length">Not used by VAM: {{ reading.ignored.join(' ') }}</small>
        </div>
        <div class="label-actions">
          <button type="button" class="primary secondary" :disabled="!reading?.plans.length" @click="saveRaw()">Save for the whole project</button>
          <button type="button" :disabled="!rawChanged" @click="resetRaw()">Reset</button>
        </div>
      </template>
      <template v-else-if="!editing">
        <div class="class-list">
          <button v-for="c in classes" :key="c.key" type="button" class="label-name class-chip"
            :style="{ '--class': colorOf(c.key) }" :aria-label="'Edit ' + c.name"
            :title="activeOf(c).map((a: any) => a.name).join(', ')" @click="open(c)">
            <span>{{ c.name }}</span>
            <span v-if="activeOf(c).length" class="class-count">{{ activeOf(c).length }}</span>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 16 16 4l4 4L8 20l-5 1zM13 7l4 4" /></svg>
          </button>
        </div>
        <small v-if="!tags">The class list is fixed for the project. Click a class to edit its attributes.</small>
        <small v-else-if="classes.length">Click a tag to edit its name and attributes.</small>
        <small v-else>No tags yet.</small>
        <slot name="add"></slot>
      </template>
      <template v-else>
        <div class="label-heading">
          <h3 class="label-name" :style="{ '--class': colorOf(editing.key) }">{{ editing.name }}</h3>
          <button type="button" @click="add()">Add an attribute</button>
        </div>
        <slot name="edit" :item="editing"></slot>
        <div class="label-layout">
          <div class="label-fields">
            <template v-if="rows.length">
              <div class="label-grid label-columns" aria-hidden="true">
                <span>Name</span><span>Input</span><span>Values</span><span>Mutable</span>
              </div>
              <div v-for="(r, n) in rows" :key="r.id" class="label-grid label-row" :data-row="r.key || 'new'"
                :class="{ unused: !r.active, invalid: problems[r.id] }">
                <div>
                  <input v-model="r.name" aria-label="Name" />
                  <small v-if="!r.active">Not used</small>
                </div>
                <select v-model="r.type" aria-label="Input" :disabled="!!r.key" @change="r.default = ''">
                  <option v-for="(name, type) in TYPES" :key="type" :value="type">{{ name }}</option>
                </select>
                <div v-if="isChoice(r)" class="label-values">
                  <span v-for="v in r.list" :key="v" class="label-value" :class="{ chosen: isDefault(r, v) }">
                    <button type="button" :aria-pressed="isDefault(r, v)" @click="r.default = v"
                      :title="isDefault(r, v) ? 'Default value' : 'Click to make it the default'">
                      <span v-if="isDefault(r, v)" aria-hidden="true">✓</span>{{ v }}
                    </button>
                    <button v-if="!r.old.includes(v)" type="button" :aria-label="'Remove ' + v" title="Remove value"
                      @click="dropValue(r, v)">×</button>
                  </span>
                  <input v-model="drafts[r.id]" aria-label="Values" placeholder="Add value" title="Press Enter to add a value"
                    @keydown.enter.prevent="take(r)" @blur="take(r)" @paste="paste(r, $event)" @keydown.backspace="back(r)" />
                </div>
                <select v-else-if="r.type === 'checkbox'" v-model="r.default" aria-label="Default value">
                  <option value="">Off</option>
                  <option :value="true">On</option>
                </select>
                <div v-else-if="r.type === 'number'" class="label-numbers">
                  <label>Min<input v-model.number="r.min" type="number" step="any" aria-label="Min" /></label>
                  <label>Max<input v-model.number="r.max" type="number" step="any" aria-label="Max" /></label>
                  <label>Step<input v-model.number="r.step" type="number" step="any" aria-label="Step" /></label>
                  <label>Default<input v-model.number="r.default" type="number" step="any" aria-label="Default" placeholder="Min" /></label>
                </div>
                <input v-else v-model="r.default" aria-label="Default value" placeholder="Default value" maxlength="1000" />
                <input v-model="r.mutable" type="checkbox" aria-label="Mutable" :disabled="!!r.key"
                  title="On: the value can change from frame to frame, such as brake lights. Off: one value for the whole object, such as color." />
                <div class="label-tools">
                  <button type="button" aria-label="Move up" title="Move up" :disabled="n === 0" @click="move(n, -1)">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 15 7-7 7 7" /></svg>
                  </button>
                  <button type="button" aria-label="Move down" title="Move down" :disabled="n === rows.length - 1" @click="move(n, 1)">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 9 7 7 7-7" /></svg>
                  </button>
                  <button type="button" :aria-label="!r.key ? 'Remove' : r.active ? 'Stop using' : 'Use again'"
                    :title="!r.key ? 'Remove' : r.active ? 'Stop using' : 'Use again'" @click="drop(r)">
                    <svg viewBox="0 0 24 24" aria-hidden="true">
                      <path v-if="!r.key" d="M6 6l12 12M6 18 18 6" />
                      <path v-else-if="r.active" d="M4 12a8 8 0 1 0 16 0 8 8 0 1 0-16 0M7 7l10 10" />
                      <path v-else d="M4 4v6h6M4 10a8 8 0 1 1 2 8" />
                    </svg>
                  </button>
                </div>
                <small v-if="problems[r.id]" role="alert">{{ problems[r.id] }}</small>
              </div>
              <small v-if="rows.some(r => r.key)">Saved attributes keep their input, Mutable and values, because labels may use them. You can add values or stop using them.</small>
            </template>
            <template v-else>
              <p>No attributes yet.</p>
              <small>For example, add Color with the values Red, Blue and White.</small>
            </template>
          </div>
          <div v-if="preview.length" class="label-preview">
            <h3>Annotators will see</h3>
            <div class="vam-side">
              <div class="body">
                <Attributes :source="sample" editable :revision="tries" @changed="tries++" />
              </div>
            </div>
          </div>
        </div>
        <div class="label-actions">
          <button type="button" class="primary secondary" @click="save()">Save for the whole project</button>
          <button type="button" @click="cancel()">Cancel</button>
        </div>
      </template>
    </div>
  </div>
</template>
<script setup lang="ts">
import { computed, ref } from 'vue';
import Attributes from '../../../../shared/Attributes.vue';
import { TYPES, addValues, colorOf, isChoice, problemsOf, readCvat, toAttributes, toCvat, toPreview, toRow } from './labels';
import type { Row } from './labels';
import './labels.less';

/** base is the list the change started from, saved the list of the server once the change is stored. */
type Change = { key: string; attributes: any[]; base: any[]; saved?: any[] };
const props = defineProps<{ classes: any[]; affects: number; tags?: boolean; store: (changes: Change[]) => Promise<boolean> }>();
const mode = ref<'constructor' | 'raw'>('constructor');

// Constructor: the chips, or the form of one class
const editing = ref<any>(null), rows = ref<Row[]>([]), before = ref(''), tried = ref(false);
/** The text being typed into the values of each row */
const drafts = ref<Record<number, string>>({});
const activeOf = (c: any) => (c.attributes || []).filter((a: any) => a.active);
const state = () => JSON.stringify([rows.value, Object.values(drafts.value).filter((e) => e.trim())]);
const formChanged = computed(() => !!editing.value && state() !== before.value);
/** Shown after the first try to save, so an empty new row is not red from the start */
const problems = computed(() => (tried.value ? problemsOf(rows.value, editing.value?.attributes) : {}));
function open(c: any) {
  editing.value = c;
  rows.value = (c.attributes || []).map(toRow);
  drafts.value = {};
  tried.value = false;
  before.value = state();
}
function cancel() {
  if (formChanged.value && !confirm('Discard the unsaved changes of ' + editing.value.name + '?')) return;
  editing.value = null;
}
function add() {
  rows.value.push(toRow());
}
/** Only a row that was never saved can be taken out. A saved one is no longer used, or used again. */
function drop(r: Row) {
  if (r.key) r.active = !r.active;
  else rows.value.splice(rows.value.indexOf(r), 1);
}
function move(n: number, by: number) {
  const [row] = rows.value.splice(n, 1);
  rows.value.splice(n + by, 0, row);
}
function take(r: Row) {
  addValues(r, drafts.value[r.id] || '');
  drafts.value[r.id] = '';
}
function paste(r: Row, e: ClipboardEvent) {
  const text = e.clipboardData?.getData('text') || '';
  if (!/[\n,]/.test(text)) return;
  e.preventDefault();
  drafts.value[r.id] = (drafts.value[r.id] || '') + text;
  take(r);
}
/** Backspace in the empty field takes out the last value that is not saved yet. */
function back(r: Row) {
  if (!drafts.value[r.id] && r.list.length && !r.old.includes(r.list[r.list.length - 1])) dropValue(r, r.list[r.list.length - 1]);
}
function dropValue(r: Row, value: string) {
  r.list.splice(r.list.indexOf(value), 1);
  if (r.default === value) r.default = '';
}
const isDefault = (r: Row, value: string) => (r.default === '' ? r.list[0] === value : r.default === value);
async function save() {
  rows.value.filter(isChoice).forEach(take);
  tried.value = true;
  if (Object.keys(problems.value).length) return;
  if (!formChanged.value) return void (editing.value = null);
  if (await props.store([{ key: editing.value.key, attributes: toAttributes(rows.value), base: editing.value.attributes || [] }])) editing.value = null;
}

// What annotators see. Nothing tried here is saved.
const tries = ref(0), answers = ref<Record<string, any>>({});
const preview = computed(() => toPreview(rows.value));
const sample: any = {
  note: () => ({ definitions: preview.value, fixed: answers.value, values: answers.value }),
  setAttribute: (d: any, value: any) => ((answers.value[d.key] = value), true),
  neighbours: () => [],
};

// Raw: the label JSON of CVAT
const text = ref(''), start = ref(''), shown = ref<any[]>([]);
const rawChanged = computed(() => mode.value === 'raw' && text.value !== start.value);
const reading = computed(() => (rawChanged.value ? readCvat(text.value, shown.value) : null));
function resetRaw() {
  shown.value = props.classes;
  text.value = start.value = toCvat(shown.value);
}
function show(to: 'constructor' | 'raw') {
  if (to === mode.value) return;
  if (changed.value && !confirm('Discard the unsaved changes?')) return;
  editing.value = null;
  if (to === 'raw') resetRaw();
  mode.value = to;
}
async function saveRaw() {
  const plans = reading.value?.plans || [];
  if (!plans.length) return;
  const changes: Change[] = plans.map(({ key, attributes }) => ({ key, attributes, base: shown.value.find((c) => c.key === key)?.attributes || [] }));
  if (await props.store(changes)) return void (mode.value = 'constructor');
  // What did get stored is not a change any more. The rest can be sent again from here.
  const stored = new Map(changes.map((c) => [c.key, c.saved]));
  shown.value = shown.value.map((c) => (stored.get(c.key) ? { ...c, attributes: stored.get(c.key) } : c));
}
const changed = computed(() => formChanged.value || rawChanged.value);
defineExpose({ changed, editing });
</script>
<style src="../../../../shared/editor.css"></style>
