<template>
  <div class="results-bar">
    <div class="actions">
      <input type="text" data-results="search" aria-label="Search by ID" placeholder="ID"
        :value="filter.text" @input="change('text', $event)" @keydown.esc="escape" />
      <button type="button" data-results="filter" title="Filter" aria-label="Filter" :class="{ active }"
        :aria-expanded="open" :aria-pressed="open" @click="open = !open">
        <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 4h18l-7 9v6l-4 2v-8Z" /></svg>
      </button>
      <button type="button" data-results="hide" :title="hideLabel" :aria-label="hideLabel" :aria-pressed="hidden" @click="emit('hide')">
        <svg aria-hidden="true" viewBox="0 0 24 24"><path :d="icons.hide" /><path v-if="hidden" d="M4 21L20 3" /></svg>
      </button>
      <button v-if="editable" type="button" data-results="lock" :title="lockLabel" :aria-label="lockLabel" :aria-pressed="locked" @click="emit('lock')">
        <svg aria-hidden="true" viewBox="0 0 24 24"><path :d="locked ? icons.lock : icons.unlock" /></svg>
      </button>
      <button type="button" data-results="collapse" :title="collapseLabel" :aria-label="collapseLabel" :aria-pressed="closed" @click="emit('collapse')">
        <svg aria-hidden="true" viewBox="0 0 24 24"><path :d="closed ? 'M7 9l5-5 5 5M7 15l5 5 5-5' : 'M7 4l5 5 5-5M7 20l5-5 5 5'" /></svg>
      </button>
    </div>
    <div v-if="open" class="filters">
      <label>Class
        <select data-results="class" aria-label="Class" :value="filter.classId" @change="change('classId', $event)">
          <option value="">Any</option>
          <option v-for="c in classes" :key="c.id" :value="c.id">{{ c.name }} ({{ c.count }})</option>
        </select>
      </label>
      <label>State
        <select data-results="state" aria-label="State" :value="filter.state" @change="change('state', $event)">
          <option v-if="!states.some(s => s.key === '')" value="">Any</option>
          <option v-for="s in states" :key="s.key" :value="s.key">{{ s.name }}</option>
        </select>
      </label>
      <label>Source
        <select data-results="source" aria-label="Source" :value="filter.source" @change="change('source', $event)">
          <option v-for="s in SOURCES" :key="s.key" :value="s.key">{{ s.name }}</option>
        </select>
      </label>
      <label>Attribute
        <select data-results="attribute" aria-label="Attribute" :value="filter.attribute" @change="change('attribute', $event)">
          <option value="">Any</option>
          <option v-for="a in choices" :key="a.key" :value="a.key">{{ a.name }}</option>
        </select>
      </label>
      <label v-if="definition">Value
        <input v-if="definition.type === 'text' || definition.type === 'number'" :type="definition.type"
          data-results="value" aria-label="Value" placeholder="Any" :value="filter.value" @input="change('value', $event)" />
        <select v-else data-results="value" aria-label="Value" :value="filter.value" @change="change('value', $event)">
          <option value="">Any</option>
          <template v-if="definition.type === 'checkbox'">
            <option value="true">Yes</option>
            <option value="false">No</option>
          </template>
          <template v-else>
            <option v-for="o in definition.options" :key="o" :value="o">{{ o }}</option>
          </template>
        </select>
      </label>
      <label>Order
        <select data-results="order" aria-label="Order" :value="filter.order" @change="change('order', $event)">
          <option value="id">ID ↑</option>
          <option value="-id">ID ↓</option>
        </select>
      </label>
    </div>
    <div v-if="active" class="summary">
      <span aria-live="polite">{{ shown }} of {{ total }}</span>
      <button type="button" data-results="clear" aria-label="Clear" @click="emit('update:filter', { ...EMPTY, order: filter.order })">Clear</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import type { Definition } from './attributes';
import { icons } from './icons';
import { EMPTY, SOURCES, isEmpty } from './results';
import type { Filter } from './results';

const props = defineProps<{
  filter: Filter;
  classes: { id: string; name: string; count: number }[];
  states: { key: Filter['state']; name: string }[];
  attributes: Definition[];
  shown: number;
  total: number;
  hidden: boolean;
  locked: boolean;
  closed: boolean;
  editable: boolean;
}>();
const emit = defineEmits<{
  (e: 'update:filter', filter: Filter): void;
  (e: 'hide'): void;
  (e: 'lock'): void;
  (e: 'collapse'): void;
}>();

const open = ref(false);
const active = computed(() => !isEmpty(props.filter));
/** The attribute in use stays in the list on a frame where no object has it. */
const known = ref<Definition>();
const choices = computed(() => known.value && known.value.key === props.filter.attribute && !props.attributes.some(a => a.key === known.value!.key)
  ? [...props.attributes, known.value] : props.attributes);
const definition = computed(() => choices.value.find(a => a.key === props.filter.attribute));
watch(definition, a => { if (a) known.value = a; });
const scope = computed(() => active.value ? 'listed' : 'all');
const hideLabel = computed(() => (props.hidden ? 'Show ' : 'Hide ') + scope.value);
const lockLabel = computed(() => (props.locked ? 'Unlock ' : 'Lock ') + scope.value);
const collapseLabel = computed(() => (props.closed ? 'Expand ' : 'Collapse ') + scope.value);

function change(key: keyof Filter, event: Event) {
  // Keep numeric and checkbox values as strings.
  const value = (event.target as HTMLInputElement | HTMLSelectElement).value;
  const next = { ...props.filter, [key]: value };
  if (key === 'attribute') next.value = '';
  emit('update:filter', next);
}

function escape(event: KeyboardEvent) {
  if (!props.filter.text) return;
  event.stopPropagation();
  event.preventDefault();
  emit('update:filter', { ...props.filter, text: '' });
}
</script>

<style scoped>
.results-bar { display: flex; flex-direction: column; gap: 5px; min-width: 0; padding: 5px; background: #2b2a2e; color: #bec1ca; font: 12px/16px 'Segoe UI', sans-serif; }
.actions, .summary { display: flex; align-items: center; justify-content: space-between; gap: 3px; }
.filters { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 4px 6px; }
.filters label { min-width: 0; }
/* Three classes, to win over the inputs of .vam-side */
.results-bar.results-bar.results-bar :is(input, select, button) { box-sizing: border-box; min-width: 0; height: 26px; padding: 0 6px; border: 1px solid #8e8e98; border-radius: 4px; background: #1e1f22; color: #fff; font: inherit; }
.results-bar.results-bar.results-bar .filters :is(input, select) { display: block; width: 100%; height: 24px; }
.actions input { flex: 1 1 0; }
.results-bar button { cursor: pointer; }
.results-bar.results-bar.results-bar .actions button { flex: 0 0 26px; padding: 0; border-color: transparent; background: transparent; color: #bec1ca; }
.actions svg { display: block; margin: auto; width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linejoin: round; stroke-linecap: round; }
.results-bar.results-bar.results-bar :is(button:hover, .actions button[aria-pressed='true']) { background: #4a494f; color: #fff; }
.results-bar.results-bar.results-bar .actions button[aria-pressed='true'] { box-shadow: inset 0 -2px #57ccef; }
.results-bar.results-bar.results-bar .actions button.active { color: #57ccef; }
.results-bar input::placeholder { color: #a9abb3; opacity: 1; }
.results-bar :focus-visible { outline: 2px solid #ffce76; outline-offset: 1px; }
@media (prefers-reduced-motion: reduce) {
  .results-bar * { transition: none; animation: none; }
}
</style>
