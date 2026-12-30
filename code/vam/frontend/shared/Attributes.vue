<!-- The attribute fields follow object-item-attribute.tsx of CVAT 2.81.0, MIT License.
     Copyright (C) 2020-2022 Intel Corporation. Copyright (C) CVAT.ai Corporation. Full text in frontend/THIRD_PARTY_LICENSES.md -->
<template>
  <section v-if="note" class="notes">
    <fieldset v-if="list.length" :disabled="!editable">
      <template v-for="d in list" :key="d.key">
        <label v-if="d.type === 'checkbox'" class="check" :data-attr="d.key">
          <input type="checkbox" :checked="values[d.key]" @change="set(d, $event.target.checked)" />
          <span>{{ d.name }}</span>
        </label>
        <fieldset v-else-if="d.type === 'radio'" class="radio" :data-attr="d.key">
          <legend>{{ d.name }}</legend>
          <label v-for="o in d.options" :key="o">
            <input type="radio" :name="uid + d.key" :value="o" :checked="values[d.key] === o" @change="set(d, o)" />
            <span>{{ o }}</span>
          </label>
        </fieldset>
        <label v-else class="field" :data-attr="d.key">
          <span>{{ d.name }}</span>
          <select v-if="d.type === 'select'" :value="values[d.key]" @change="set(d, $event.target.value)">
            <option v-for="o in d.options" :key="o" :value="o">{{ o }}</option>
          </select>
          <input v-else-if="d.type === 'number'" type="number" :min="d.options.min" :max="d.options.max" :step="d.options.step" :value="values[d.key]" @change="number(d, $event)" />
          <textarea v-else maxlength="1000" :rows="Math.min(5, String(values[d.key] ?? '').split('\n').length)" :value="values[d.key]" @change="set(d, $event.target.value)"></textarea>
        </label>
      </template>
    </fieldset>
    <label v-if="note.z !== undefined" class="field">
      <span title="Shapes with a higher number lie in front">Layer</span>
      <input type="number" step="1" :disabled="!editable" :value="note.z" data-attr="z" @change="order($event)" />
    </label>
    <div v-if="note.group" class="group">
      <span>Group {{ note.group }}{{ mates.length ? ' · with ' + mates.map((e) => e.title).join(', ') : '' }}</span>
      <button v-if="editable" type="button" @click="act(source.leaveGroup())">Leave group</button>
    </div>
    <small v-if="notice" role="alert">{{ notice }}</small>
  </section>
</template>
<script setup lang="ts">
/** Attributes, drawing order and group of the chosen object. All rules are in attributes.ts and in the tools. */
import { computed, ref, watch } from 'vue';
import { Definition, Notes, clampOrder, fill, valid } from './attributes';

const props = defineProps<{ source: Notes; editable: boolean; revision: number }>();
const emit = defineEmits<{ (e: 'changed'): void }>();
const notice = ref('');
const uid = `a${Math.random().toString(36).slice(2)}-`;
const note = computed(() => {
  void props.revision;
  return props.source.note();
});
const list = computed(() => (note.value?.definitions || []).filter((e) => e.active));
const values = computed(() => ({ ...fill(list.value, note.value?.fixed || {}, false), ...fill(list.value, note.value?.values || {}, true) }));
const mates = computed(() => {
  void props.revision;
  return props.source.neighbours().filter((e) => e.group && e.group === note.value?.group);
});
watch(() => props.revision, () => (notice.value = ''));

function act(done: boolean) {
  if (done) emit('changed');
}
function set(definition: Definition, value: any) {
  act(props.source.setAttribute(definition, value));
}
function number(definition: Definition, event: any) {
  const { min, max } = definition.options, typed = event.target.value;
  const value = Math.min(max, Math.max(min, Number(typed)));
  if (typed === '' || !valid(definition, value)) {
    event.target.value = values.value[definition.key];
    return;
  }
  event.target.value = value;
  notice.value = value === Number(typed) ? '' : `${definition.name} goes from ${min} to ${max}`;
  set(definition, value);
}
function order(event: any) {
  const z = clampOrder(Number(event.target.value));
  event.target.value = z;
  act(props.source.setOrder!(z));
}
</script>
<style scoped>
.notes { font-size: 12px; line-height: 16px; }
.notes fieldset { min-width: 0; margin: 0; padding: 0; border: 0; }
.notes .field { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 2fr); align-items: center; gap: 6px; margin: 5px 0 0; }
.notes .field > span { line-height: 1.1; overflow-wrap: anywhere; }
.notes .field select, .notes .field input, .notes .field textarea { width: 100%; min-width: 0; height: 24px; margin: 0; padding: 0 6px; border-radius: 4px; }
.notes .field textarea { height: auto; min-height: 24px; padding: 3px 6px; line-height: 16px; resize: none; }
.notes .check, .notes .radio label { display: flex; align-items: center; gap: 8px; min-height: 22px; margin: 0; cursor: pointer; overflow-wrap: anywhere; }
.notes .check { margin-top: 5px; }
.notes .check input, .notes .radio input { flex: none; width: 14px; height: 14px; min-height: 0; margin: 0; padding: 0; accent-color: #57ccef; }
.notes .check input:disabled, .notes .radio input:disabled { appearance: none; box-sizing: border-box; height: 14px !important; min-height: 0 !important; padding: 0 !important; border: 1px solid #808087; border-radius: 3px; background: transparent; }
.notes .radio input:disabled { border-radius: 50%; }
.notes .check input:disabled:checked, .notes .radio input:disabled:checked { background: #bec1ca; box-shadow: inset 0 0 0 2px #1e1f22; opacity: 1; }
.notes .radio { margin-top: 5px; padding: 1px 6px 3px; border: 1px solid #57575c; border-radius: 6px; }
.notes .radio legend { width: auto; max-width: 80%; margin: 0 auto; padding: 0 8px; border: 0; overflow: hidden; color: inherit; font-size: 12px; line-height: 14px; text-align: center; text-overflow: ellipsis; white-space: nowrap; }
.notes .group { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 2px 6px; margin-top: 5px; }
.notes button { min-height: 22px; padding: 1px 7px; border-radius: 4px; }
</style>
