<template>
  <div class="frame-tags">
    <h3>Frame tags</h3>
    <p>A tag describes the whole frame, such as the weather. It has no shape, and its attributes are its own. Used in 2D tasks.</p>
    <LabelsEditor :key="round" ref="editor" tags :classes="shown" :affects="0" :store="store">
      <template #edit="{ item }">
        <div class="tag-tools">
          <label>Tag name<input v-model="name" maxlength="100" /></label>
          <button type="button" :disabled="busy || !name.trim() || name.trim() === item.name" @click="rename(item)">Rename</button>
          <button type="button" :disabled="busy" @click="remove(item)">Remove tag</button>
        </div>
      </template>
      <template #add>
        <form class="tag-add" @submit.prevent="add()">
          <input v-model="fresh" maxlength="100" placeholder="For example Scene" aria-label="Name of the new tag" />
          <button :disabled="busy || !fresh.trim()">Add a tag</button>
        </form>
      </template>
    </LabelsEditor>
    <p v-if="problem" role="alert">{{ problem }}</p>
  </div>
</template>
<script setup lang="ts">
/** The tags of a project for whole frames, as labels of type tag in CVAT. Their attributes use the form of the classes. */
import { computed, ref, watch } from 'vue';
import { keyFrom } from '../../../../shared/attributes';
import { vam, vamMessage } from '../../../../shared/vam';
import LabelsEditor from './LabelsEditor.vue';

const props = defineProps<{ path: string; tags: any[]; store: (changes: any[]) => Promise<boolean> }>();
const emit = defineEmits<{ (e: 'saved', tags: any[]): void }>();
const editor = ref<any>(), fresh = ref(''), name = ref(''), problem = ref(''), busy = ref(false), round = ref(0);
const shown = computed(() => props.tags.filter((e) => e.active));
// Each tag starts from its own name, not from what was typed for another one.
watch(() => editor.value?.editing, (item) => (name.value = item?.name || ''));

async function save(change: (list: any[]) => any[]) {
  busy.value = true;
  problem.value = '';
  try {
    // The whole list is replaced, so it starts from what the server has now.
    const now = (await vam('GET', props.path + '/classes')).tags || [];
    const list = now.map(({ key, name, active }: any) => ({ key, name, active }));
    const answer = await vam('PUT', props.path + '/tags', { tags: change(list), base: list });
    emit('saved', answer.tags);
    return true;
  } catch (e) {
    problem.value = vamMessage(e);
    return false;
  } finally {
    busy.value = false;
  }
}
const same = (a: string, b: string) => a.trim().toLowerCase() === b.trim().toLowerCase();
async function add() {
  const text = fresh.value.trim();
  if (shown.value.some((e) => same(e.name, text))) return void (problem.value = `There is already a tag ${text}.`);
  // A removed tag of the same name comes back with its attributes.
  const old = props.tags.find((e) => same(e.name, text));
  // The prefix keeps it apart from the keys of the object classes.
  const key = old?.key || keyFrom('tag ' + text, props.tags.map((e) => e.key));
  if (await save((list) => (old ? list.map((e) => (e.key === key ? { ...e, active: true } : e)) : [...list, { key, name: text, active: true }]))) fresh.value = '';
}
/** The form starts again, because it holds the tag as it was. */
function close() {
  round.value++;
}
const leaves = () => !editor.value?.changed || confirm('Discard the unsaved attributes of this tag?');
async function rename(item: any) {
  const text = name.value.trim();
  if (!leaves()) return;
  if (await save((list) => list.map((e) => (e.key === item.key ? { ...e, name: text } : e)))) close();
}
async function remove(item: any) {
  if (!confirm(`Remove the tag ${item.name}? Frames that already have it keep it.`)) return;
  if (await save((list) => list.map((e) => (e.key === item.key ? { ...e, active: false } : e)))) close();
}
defineExpose({ changed: computed(() => !!editor.value?.changed) });
</script>
<style lang="less">
.vam-work .frame-tags {
  margin-top: 24px;
  .tag-tools, .tag-add { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 8px; }
  .tag-tools { margin-bottom: 12px; }
  .tag-add { margin-top: 12px; }
  .tag-tools input, .tag-add input { width: 220px; }
  .label-frame { border-radius: 12px; }
}
</style>
