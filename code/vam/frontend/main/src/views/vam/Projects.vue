<template>
  <main class="vam-work projects">
    <div class="work-inner">
      <header class="work-row">
        <div><h1 class="sr-only">Projects</h1><p>Projects you manage. Open one to prepare data, create tasks and follow progress.</p></div>
        <div class="actions">
          <button :disabled="busy" @click="load">Refresh</button>
          <button v-if="lead" class="primary" :aria-expanded="creating" @click="creating = !creating">{{ creating ? 'Close' : '+ Create project' }}</button>
        </div>
      </header>
      <form v-if="creating" class="panel form-grid lead-fields" @submit.prevent="create">
        <label>Project name<input v-model.trim="name" required maxlength="100" /></label>
        <label>Class version<input v-model.trim="version" required /></label>
        <button class="primary" :disabled="busy || !name || !version">Create and open project</button>
      </form>
      <p v-if="error" role="alert" class="notice warn">{{ error }}</p>
      <p v-if="busy && rows.length" class="working" role="status">Working…</p>
      <section class="panel list-panel">
        <div class="filters">
          <label class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="M15 15l6 6"/></svg><input v-model="query" type="search" placeholder="Search projects…" aria-label="Search projects" /></label>
          <div v-if="rows.some(needy)" class="chips" role="group" aria-label="Filter projects">
            <button :aria-pressed="!only" @click="only = false">All <b>{{ rows.length }}</b></button>
            <button :aria-pressed="only" @click="only = true">Needs attention <b>{{ rows.filter(needy).length }}</b></button>
          </div>
        </div>
        <div class="project-columns" aria-hidden="true"><span>Project</span><span>Progress</span><span>Task status</span></div>
        <router-link v-for="p in shown" :key="p.project_id" class="project-row" :class="{ needy: needy(p) }" :to="'/vam-projects/' + p.project_id">
          <div><strong>{{ p.name }}</strong><small>#{{ p.project_id }} · {{ p.class_version }}</small></div>
          <div v-if="p.total">
            <small><strong>{{ p.percent }}%</strong> · {{ p.accepted }} / {{ p.total }} tasks accepted</small>
            <progress :value="p.accepted" :max="p.total" :aria-label="p.percent + '%'"></progress>
          </div>
          <small v-else>No tasks yet</small>
          <div class="actions">
            <span v-if="p.waiting" class="pill open">{{ p.waiting }} unassigned</span>
            <span v-if="p.reviewing" class="pill review1">{{ p.reviewing }} in review</span>
            <span v-if="p.drawing" class="pill annotating">{{ p.drawing }} labeling</span>
          </div>
        </router-link>
        <div v-if="!shown.length" class="empty" role="status">
          <strong>{{ error && !rows.length ? 'Project list unavailable' : busy ? 'Loading projects…' : rows.length ? 'No project matches your search' : 'You do not manage any project yet' }}</strong>
          <p v-if="!busy && !rows.length" v-show="!error">{{ lead ? 'Click Create project to start.' : 'A Lead creates a project and gives you the manager role.' }}</p>
        </div>
      </section>
    </div>
  </main>
</template>
<script lang="ts" setup>
  import { computed, onMounted, ref } from 'vue';
  import { useRouter } from 'vue-router';
  import { vam, vamMessage } from '../../../../shared/vam';
  import { listTasks } from '../../../../shared/work';
  import { progressOf } from '../../../../shared/flow';
  import { whoAmI } from './who';
  import './workspace.less';
  import './manage.less';

  const router = useRouter();
  const rows = ref<any[]>([]);
  const lead = ref(false);
  const busy = ref(false);
  const creating = ref(false);
  const error = ref('');
  const query = ref('');
  /** Something waits for the manager or a reviewer */
  const only = ref(false);
  const needy = (p: any) => !!(p.waiting || p.reviewing);
  const name = ref('');
  const version = ref('classes-v1');
  const shown = computed(() => rows.value.filter((p) => (!only.value || needy(p)) && ('#' + p.project_id + ' ' + p.name).toLowerCase().includes(query.value.trim().toLowerCase())));

  async function guarded(work: () => Promise<void>) {
    if (busy.value) return;
    busy.value = true;
    error.value = '';
    try { await work(); }
    catch (e) { error.value = vamMessage(e); }
    finally { busy.value = false; }
  }
  const load = () => guarded(async () => {
    const [me, tasks] = await Promise.all([whoAmI(true), listTasks(true)]);
    lead.value = me.is_lead;
    rows.value = me.projects.filter((p) => p.roles.includes('manager')).reverse()
      .map((p) => ({ ...p, ...progressOf(tasks.filter((t) => t.project_id === p.project_id)) }));
    // The filter is hidden when nothing needs attention, so it must not stay on.
    if (!rows.value.some(needy)) only.value = false;
  });
  const create = () => guarded(async () => {
    const project = await vam('POST', '/projects', { name: name.value, class_version: version.value }).catch((e) => {
      throw e.uncertain ? new Error('The new project was not confirmed. Reload the page and look for it in the list before you try again, to avoid a second one.') : e;
    });
    await whoAmI(true).catch(() => {});
    await router.push('/vam-projects/' + project.project_id);
  });
  onMounted(load);
</script>
