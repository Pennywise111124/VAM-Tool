<template>
  <span v-if="task.priority === 'high'" class="mark-high"><span aria-hidden="true">↑ </span>High priority</span>
  <span v-else-if="task.priority === 'low'" class="mark-low"><span aria-hidden="true">↓ </span>Low priority</span>
  <span v-if="due" :class="'due-' + due.level">{{ due.text }}</span>
</template>
<script lang="ts" setup>
  import { computed } from 'vue';
  import { dueOf } from './lists';

  const props = defineProps<{ task: any }>();
  const due = computed(() => dueOf(props.task));
</script>
