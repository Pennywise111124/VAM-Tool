<template>
  <section class="panel work-time" aria-label="Working time">
    <div class="work-row">
      <div>
        <h2>Working time</h2>
        <small>Time annotators spent on each label in accepted tasks. Pauses over 5 seconds are left out.</small>
      </div>
      <button type="button" :disabled="busy" @click="load">Refresh</button>
    </div>
    <p v-if="error" class="notice warn" role="alert">{{ error }}</p>
    <p v-if="busy" role="status">Loading…</p>
    <template v-if="stats">
      <p v-if="!stats.groups.length">No labels in accepted tasks yet.</p>
      <table v-else class="mapping plain">
        <thead>
          <tr><th scope="col">Label type</th><th scope="col">Source</th><th scope="col">Labels</th><th scope="col">Measured</th><th scope="col">Median per label</th><th scope="col">Total</th></tr>
        </thead>
        <tbody>
          <tr v-for="g in stats.groups" :key="g.kind + ' ' + g.source">
            <td>{{ LABEL_KINDS[g.kind] || g.kind }}</td>
            <td>{{ sourceName(g.source) }}</td>
            <td>{{ g.labels }}</td>
            <td>{{ g.measured }}</td>
            <td>{{ duration(g.median_ms) }}</td>
            <td>{{ duration(g.total_ms) }}</td>
          </tr>
        </tbody>
      </table>
      <p v-if="stats.discarded.labels">
        {{ stats.discarded.labels }} deleted {{ stats.discarded.labels === 1 ? 'label' : 'labels' }}, {{ discardedTime(stats.discarded) }}. Not part of the table.
      </p>
      <p>A label counts as measured only when every change to it was timed. Review time and waiting time are not measured.</p>
    </template>
  </section>
</template>

<script setup lang="ts">
  import { onMounted, ref } from 'vue';
  import { vam, vamMessage } from '../../../../shared/vam';
  import { discardedTime, duration, LABEL_KINDS, sourceName } from './times';

  interface Group { kind: string; source: string; labels: number; measured: number; median_ms: number | null; total_ms: number | null }
  interface Stats { groups: Group[]; discarded: { labels: number; unmeasured: number; total_ms: number | null } }

  const props = defineProps<{ projectId: number }>();
  const stats = ref<Stats>();
  const busy = ref(false);
  const error = ref('');

  async function load() {
    if (busy.value) return;
    busy.value = true;
    error.value = '';
    try {
      stats.value = await vam<Stats>('GET', '/projects/' + props.projectId + '/stats');
    } catch (e) {
      // Old numbers next to an error look current.
      stats.value = undefined;
      error.value = 'Could not load the working time. ' + vamMessage(e);
    } finally {
      busy.value = false;
    }
  }
  onMounted(load);
</script>
