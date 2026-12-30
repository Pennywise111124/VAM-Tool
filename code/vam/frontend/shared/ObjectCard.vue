<template>
  <div class="object-card">
    <select v-if="classes" class="class-pick" aria-label="Class" :title="tag ? 'Tag of this frame' : 'Class of the object on all frames'" :value="classId" :disabled="!open" @change="$emit('class', $event.target.value)">
      <option v-for="c in classes" :key="c.id" :value="c.id">{{ c.name }}</option>
    </select>
    <ObjectActions v-if="!tag" :tools="tools" :data="data" :kind="kind" :editable="editable" :frame="frame" :revision="revision" :eye="eye" @go="$emit('go', $event)" @changed="$emit('changed')" />
    <Attributes :source="notes || tools" :editable="open" :revision="revision" @changed="$emit('changed')" />
    <button v-if="open && classes && data.single && !tag" type="button" class="convert" title="The shape is on this frame only" @click="tools.follow(); $emit('changed')">Convert to track</button>
  </div>
</template>
<script setup lang="ts">
/** Class, state and attributes of one object, as dense as the object card of CVAT (MIT). Used in the results and on a right click. */
import { computed } from 'vue';
import Attributes from './Attributes.vue';
import ObjectActions from './ObjectActions.vue';
import type { EditorKind } from './commands';

/** The eye and the lock are for the card on a right click, the list has its own.
 * The tools and notes belong to this object, which does not have to be the selected one. */
const props = defineProps<{ tools: any; notes?: any; data: any; kind: EditorKind; classes?: any[]; classId?: string; editable: boolean; frame?: number; revision: number; eye?: boolean; tag?: boolean }>();
defineEmits<{ (e: 'go', frame: number | undefined): void; (e: 'changed'): void; (e: 'class', id: string): void }>();
/** Neither view only nor locked */
const open = computed(() => (void props.revision, props.editable && !props.tools.locks.has(props.data.trackId)));
</script>
<style>
.vam-side .object-card { display: flex; flex-direction: column; gap: 4px; font-size: 12px; line-height: 16px; }
.vam-side .object-card :is(select, input:not([type='checkbox'])) { height: 24px; padding: 0 6px; border-radius: 4px; }
.vam-side .object-card .class-pick { width: 100%; font-weight: 600; }
.vam-side .object-card .convert { align-self: flex-start; height: 24px; padding: 0 8px; border-radius: 4px; }
</style>
