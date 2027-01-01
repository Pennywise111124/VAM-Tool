<template>
  <details v-if="lead && selected.length" class="panel fold">
    <summary><h2>Draw a sample for review 2</h2><small>{{ selected.length }} selected</small></summary>
    <p>By default, every task needs both reviews. The server draws a random sample once.</p>
    <form @submit.prevent="save()">
      <div class="form-grid">
        <label>Percentage for review 2
          <input v-model.number="percent" type="number" min="1" max="99" step="1" required :disabled="busy" />
        </label>
        <label>Reason
          <input v-model.trim="reason" required maxlength="500" :disabled="busy" />
        </label>
        <button :disabled="busy || !!problem || !reason">Draw sample</button>
      </div>
      <p v-if="problem" class="notice warn">{{ problem }}</p>
      <p v-else aria-live="polite">{{ preview }}</p>
    </form>
  </details>
  <p v-if="error" class="notice warn" role="alert">{{ error }}</p>
  <p v-if="message" class="notice" role="status">{{ message }}</p>
  <section v-if="samples.length" class="panel">
    <h2>Review 2 samples</h2>
    <details v-for="sample in samples" :key="sample.sample_id" class="fold">
      <summary>
        <strong>Sample #{{ sample.sample_id }} · {{ sample.percent }}% · {{ sample.stopped_at ? 'Stopped' : 'Active' }}</strong>
        <small>{{ localTime(sample.created_at) }}</small>
      </summary>
      <p>User #{{ sample.created_by }} drew this sample on {{ localTime(sample.created_at) }}.</p>
      <p><strong>Reason</strong> {{ sample.reason }}</p>
      <p v-if="sample.stopped_at">
        User #{{ sample.stopped_by }} stopped this sample on {{ localTime(sample.stopped_at) }}.
        The table shows the original draw.
      </p>
      <button v-else-if="lead" type="button" :disabled="busy" @click="save(sample)">Stop sample</button>
      <table class="mapping">
        <thead><tr><th scope="col">Task</th><th scope="col">Draw for review 2</th><th scope="col">Current state</th></tr></thead>
        <tbody>
          <tr v-for="task in sample.tasks" :key="task.task_id">
            <td>#{{ task.task_id }}</td>
            <td>{{ task.picked ? 'Selected' : 'Not selected' }}</td>
            <td>{{ STATES[task.state] || task.state }}</td>
          </tr>
        </tbody>
      </table>
    </details>
  </section>
</template>

<script setup lang="ts">
  import { computed, onMounted, ref } from 'vue';
  import { vam, vamMessage } from '../../../../shared/vam';
  import { localTime, STATES } from './names';

  interface Task { task_id: number; state: string }
  interface Sample {
    sample_id: number;
    percent: number;
    reason: string;
    created_by: number;
    created_at: string;
    stopped_by: number | null;
    stopped_at: string | null;
    tasks: (Task & { picked: boolean })[];
  }

  const props = defineProps<{ projectId: number; selected: Task[]; lead: boolean }>();
  const emit = defineEmits(['changed']);
  const path = '/projects/' + props.projectId + '/samples';
  const samples = ref<Sample[]>([]);
  const percent = ref(50);
  const reason = ref('');
  const busy = ref(false);
  const error = ref('');
  const message = ref('');

  const problem = computed(() => {
    if (props.selected.length > 1000) return 'Select up to 1,000 tasks at a time.';
    if (!Number.isInteger(percent.value) || percent.value < 1 || percent.value > 99)
      return 'Enter a whole number from 1 to 99.';
    if (props.selected.some(t => ['review2', 'accepted', 'cancelled'].includes(t.state)))
      return 'Remove tasks in review 2 and any accepted or cancelled tasks.';
    const drawn = new Set(samples.value.flatMap(s => s.tasks.map(t => t.task_id)));
    if (props.selected.some(t => drawn.has(t.task_id))) return 'Remove tasks that were already in a sample. A task can be drawn only once.';
    return '';
  });
  const preview = computed(() => {
    const total = props.selected.length;
    const count = Math.max(1, Math.round(total * percent.value / 100));
    if (count === total) return total === 1 ? 'The selected task will need both reviews.' : 'All ' + total + ' selected tasks will need both reviews.';
    return count + ' of ' + total + ' selected tasks will need review 2. The rest will be accepted as soon as they pass review 1.';
  });

  async function load() {
    if (busy.value) return;
    busy.value = true;
    error.value = '';
    try {
      samples.value = await vam('GET', path);
    } catch (e) {
      error.value = 'Could not load the samples. ' + vamMessage(e);
    } finally {
      busy.value = false;
    }
  }
  onMounted(load);
  defineExpose({ load });

  async function save(sample?: Sample) {
    if (busy.value || !props.lead) return;
    if (!sample && (!props.selected.length || problem.value || !reason.value)) return;
    const question = sample
      ? 'Stop sample #' + sample.sample_id + '? Unfinished tasks will need both reviews again. Accepted tasks will stay accepted. These tasks cannot be drawn again.'
      : 'Draw a random sample now? ' + preview.value;
    if (!window.confirm(question)) return;
    busy.value = true;
    error.value = message.value = '';
    try {
      if (sample) {
        const stopped = await vam<Sample>('POST', path + '/' + sample.sample_id + '/stop');
        Object.assign(sample, stopped);
        message.value = 'Sample #' + sample.sample_id + ' was stopped.';
      } else {
        const drawn = await vam<Sample>('POST', path, {
          percent: percent.value, task_ids: props.selected.map(t => t.task_id), reason: reason.value,
        });
        samples.value.unshift(drawn);
        message.value = 'Sample #' + drawn.sample_id + ' was drawn.';
        reason.value = '';
        percent.value = 50;
      }
      emit('changed');
    } catch (e: any) {
      error.value = e.uncertain ? 'The result is unknown. Refresh the task list before trying again.'
        : e.data?.task_ids?.length ? 'These tasks cannot be drawn. Check their history and the samples below. Task IDs: ' + e.data.task_ids.join(', ')
        : vamMessage(e);
    } finally {
      busy.value = false;
    }
  }
</script>
