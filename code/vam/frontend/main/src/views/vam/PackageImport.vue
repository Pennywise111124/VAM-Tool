<template>
  <section class="panel package-import" aria-label="Import">
    <h2>Import a VAM package</h2>
    <p>The sequence must be registered in this project and have no tasks yet. The package is checked first, and nothing is written until you confirm.</p>
    <div class="actions">
      <label>Package (.zip)
        <input ref="input" type="file" accept=".zip,application/zip" :disabled="!!working" @click="clear" @change="choose" />
      </label>
    </div>
    <p v-if="working" role="status">{{ working }}</p>
    <p v-if="error" class="notice warn" role="alert">{{ error }}</p>
    <p v-if="done" class="notice" role="status">{{ done }} <router-link :to="'/vam-projects/' + projectId + '/tasks'">Open the tasks</router-link></p>
    <div v-if="report" role="group" aria-label="Result of the check">
      <h3>{{ report.valid ? 'The package can be imported' : 'The package has errors' }}</h3>
      <p>{{ summary(report) }}</p>
      <template v-for="list in listsOf(report)" :key="list.title">
        <details :open="list.open">
          <summary>{{ list.title }} · {{ list.total }}</summary>
          <ul><li v-for="(line, i) in list.lines" :key="i">{{ line }}</li></ul>
          <p v-if="list.total > list.lines.length">And {{ list.total - list.lines.length }} more.</p>
        </details>
      </template>
      <button v-if="report.valid && report.tasks.length" type="button" class="primary" :disabled="!!working" @click="confirm">
        Import {{ report.tasks.length }} {{ report.tasks.length === 1 ? 'task' : 'tasks' }}
      </button>
      <p v-else-if="report.valid">Nothing in this package can be imported yet.</p>
    </div>
  </section>
</template>

<script setup lang="ts">
  import { ref } from 'vue';
  import { VamError, vamMessage, vamPackage } from '../../../../shared/vam';
  import { listsOf, MAX_PACKAGE, Report, summary } from './packages';

  const props = defineProps<{
    projectId: number;
    /** Called even when the person went to another tab meanwhile. An event would be lost. */
    imported: () => void;
  }>();
  const input = ref<HTMLInputElement>();
  const working = ref('');
  const error = ref('');
  const done = ref('');
  const report = ref<Report>();
  /** The checked bytes, so a file changed on disk in between is not what gets imported. */
  let zip: Blob | undefined;

  const send = (confirmed: boolean) =>
    vamPackage<{ report: Report }>('/projects/' + props.projectId + '/imports' + (confirmed ? '?confirm=true' : ''), zip!);

  /** Runs before the file window opens. Without it the browser says nothing when the same file is chosen again after a fix. */
  function clear() {
    if (input.value) input.value.value = '';
    error.value = done.value = '';
    report.value = zip = undefined;
  }

  async function choose() {
    const file = input.value?.files?.[0];
    error.value = done.value = '';
    report.value = zip = undefined;
    if (!file) return;
    if (file.size > MAX_PACKAGE) {
      error.value = 'The file is larger than 200 MB.';
      return;
    }
    working.value = 'Checking ' + file.name + '…';
    try {
      zip = new Blob([await file.arrayBuffer()], { type: 'application/zip' });
      report.value = (await send(false)).report;
    } catch (e) {
      error.value = refused(e);
    } finally {
      working.value = '';
    }
  }

  async function confirm() {
    if (working.value || !zip) return;
    working.value = 'Importing…';
    error.value = '';
    try {
      const { report: written } = await send(true);
      done.value = 'Imported ' + summary(written) + ' The new tasks have no people yet.';
      report.value = zip = undefined;
      if (input.value) input.value.value = '';
      props.imported();
    } catch (e) {
      // The check no longer holds, so the package has to be chosen and checked again.
      if (input.value) input.value.value = '';
      report.value = zip = undefined;
      error.value = e instanceof VamError && e.uncertain
        ? 'The result is unknown. Open the tasks before you try again. A package cannot be imported twice into the same sequence.'
        : refused(e);
    } finally {
      working.value = '';
    }
  }

  /** The server names the file or field that is wrong, which is what the person needs here. */
  function refused(e: any) {
    return e instanceof VamError && [400, 409, 422].includes(e.status) ? 'The package was refused. ' + e.message + '.' : vamMessage(e);
  }
</script>
