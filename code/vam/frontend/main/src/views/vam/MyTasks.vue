<template>
  <main class="vam-work my-tasks">
    <div class="work-inner">
      <header class="work-row">
        <div><h1 class="sr-only">My tasks</h1><p>Tasks assigned to you for labeling or review.</p></div>
        <button :disabled="busy" @click="load()" :aria-busy="busy">Refresh</button>
      </header>
      <section v-if="next" class="next-task" :class="{ returned: next.state === 'rework' }" aria-label="Next task">
        <div>
          <small class="eyebrow">Next task</small>
          <h2>{{ KINDS[next.kind] }} #{{ next.task_id }} <span class="pill" :class="next.state">{{ STATES[next.state] || next.state }}</span></h2>
          <p>{{ next.project_name }} · {{ next.source_key }} · Frames {{ next.first_idx }}<template v-if="next.last_idx !== next.first_idx">–{{ next.last_idx }}</template></p>
          <p class="plan"><PlanMarks :task="next" /><span v-if="next.progress">{{ progressText(next) }}</span></p>
          <p v-if="next.note" class="task-note"><strong>Note</strong> {{ next.note }}</p>
        </div>
        <a class="btn primary big" :href="editorUrl(next)">{{ next.role === 'annotator' ? 'Open editor' : 'Review' }}</a>
      </section>
      <section ref="list" class="panel list-panel">
        <div class="chips" role="group" aria-label="Quick task filter">
          <button v-for="(item, i) in groups" :key="item.name" :aria-pressed="group === i && !status && !round"
            :class="{ faint: !busy && !tasks.some(item.match) }" @click="group = i; status = round = ''">
            {{ item.name }} <b>{{ busy ? '…' : tasks.filter(item.match).length }}</b>
          </button>
          <button :class="{ faint: !busy && !tasks.some((t) => waits(t, r)) }"
            v-for="r in rounds" :key="r" :aria-pressed="round === r" @click="reset(); round = r">
            Waiting for review {{ r.slice(-1) }} <b>{{ tasks.filter((t) => waits(t, r)).length }}</b>
          </button>
        </div>
        <div class="filters">
          <label class="search">
            <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="M15 15l6 6"/></svg>
            <input v-model="query" type="search" placeholder="Search task number, project or sequence…" aria-label="Search tasks" />
          </label>
          <select v-model="kind" aria-label="Label type"><option value="">All label types</option>
            <option v-for="(_, key) in TOOLS" :key="key" :value="key">{{ KINDS[key] }}</option>
          </select>
          <select v-model="status" aria-label="State" @change="group = 0; round = ''">
            <option value="">{{ group ? groups[group].name : 'All states' }}</option>
            <option v-for="(name, key) in OWN_STATES" :key="key" :value="key">{{ name }}</option>
          </select>
          <button v-if="query || kind || status || round || group" class="quiet" @click="reset">Clear filters</button>
        </div>
        <p v-if="error" role="alert" class="notice warn">{{ error }} <button :class="{ primary: !next }" @click="load()">Try again</button></p>
        <div v-if="filtered.length" class="task-list">
          <div class="task-row headings"><span>Type / task</span><span>Project / sequence</span><span>Frames</span><span>Role</span><span>State</span><span>Due</span><span>Actions</span></div>
          <article class="task-row" v-for="t in shown" :key="t.task_id" :class="{ returned: t.state === 'rework' && t.role === 'annotator' }">
            <div class="identity">
              <span class="kind-icon" :class="t.kind" aria-hidden="true">
                <svg viewBox="0 0 24 24"><path :d="icons[t.kind] || icons.box2d"/></svg>
              </span>
              <div><span v-if="t.priority==='high'" class="mark-high" role="img" aria-label="High priority" title="High priority">↑</span><span v-else-if="t.priority==='low'" class="mark-low" role="img" aria-label="Low priority" title="Low priority">↓</span> <strong>{{ KINDS[t.kind] || t.kind }}</strong><small>#{{ t.task_id }}</small></div>
            </div>
            <div><strong>{{ t.project_name }}</strong><small>{{ t.source_key }}</small></div>
            <div class="frame-range"><span>Frames </span>{{ t.first_idx }}<template v-if="t.last_idx !== t.first_idx">–{{ t.last_idx }}</template><small :title="PROGRESS_HELP">{{ progressText(t) }}</small></div>
            <div>{{ ROLES[t.role] || t.role }}</div>
            <div><span class="dot" :class="t.state">{{ STATES[t.state] || t.state }}</span></div>
            <div class="due" :class="'due-' + (dueOf(t)?.level || 'none')"><span class="due-word">Due </span>{{ dueShort(t) }}</div>
            <div class="actions">
              <router-link class="btn quiet" :to="'/vam-tasks/' + t.task_id">{{ t.state === 'accepted' ? 'View' : 'Details' }}</router-link>
              <a class="btn" :class="{ main: myTurn(t) }" v-if="TOOLS[t.kind] && t.state !== 'accepted'" :href="editorUrl(t)" :aria-label="(myTurn(t) ? (t.role === 'annotator' ? 'Open editor' : 'Review') : 'View') + ' task ' + t.task_id">{{ myTurn(t) ? (t.role === 'annotator' ? 'Open editor' : 'Review') : 'View' }}</a>
            </div>
          </article>
        </div>
        <div v-else-if="!error" class="empty" role="status">
          <template v-if="busy"><strong>Loading tasks…</strong></template>
          <template v-else-if="!tasks.length">
            <strong>No tasks assigned to you yet</strong>
            <p>Tasks appear here when a manager assigns them.</p>
            <router-link v-if="manages" class="btn primary" to="/vam-projects/list">Open projects</router-link>
          </template>
          <template v-else>
            <strong>{{ group === 1 && !tasks.some(myTurn) ? 'Nothing is waiting for you' : 'No task matches the filters' }}</strong>
            <button :class="{ primary: !next }" @click="reset">Show all tasks</button>
          </template>
        </div>
        <footer>
          <small aria-live="polite">{{ range }} / {{ tasks.length }} tasks</small>
          <nav v-if="pages > 1" class="pager" aria-label="Pages">
            <button :disabled="page === 1" @click="turn(-1)">Previous</button>
            <span>Page {{ page }} of {{ pages }}</span>
            <button :disabled="page === pages" @click="turn(1)">Next</button>
          </nav>
        </footer>
      </section>
    </div>
  </main>
</template>

<script lang="ts" setup>
  import { computed, onMounted, ref, watch } from 'vue';
  import { vamMessage } from '../../../../shared/vam';
  import { abilities } from '../../../../shared/flow';
  import { whoAmI } from './who';
  import { TOOLS, STATES, KINDS, ROLES } from './names';
  import PlanMarks from './PlanMarks.vue';
  import { PROGRESS_HELP, found, kept, progressText, usePages, dueOf, dueShort } from './lists';
  import './workspace.less';
  import { myTurn, listTasks, editorUrl } from '../../../../shared/work';

  const tasks = ref<any[]>([]);
  const manages = ref(false);
  const rounds = computed(() => ['review1', 'review2'].filter((r) => tasks.value.some((t) => t.role === r)));
  const next = computed(() => tasks.value.find((t) => myTurn(t) && TOOLS[t.kind]));
  const busy = ref(false);
  const error = ref('');
  const query = ref('');
  const kind = ref('');
  const status = ref('');
  // The review round chosen with a button: only the tasks this person has to review in it.
  const round = ref('');
  const waits = (t: any, r: string) => t.role === r && t.state === r;
  const group = ref(1);
  const icons: Record<string, string> = {
    box2d: 'M4 8V4h4m8 0h4v4m0 8v4h-4m-8 0H4v-4M8 8h8v8H8z',
    mask2d: 'M4 8L14 3l7 8-5 9-12-2zM5 13l9-9M7 18l10-10M12 19l8-8',
    box3d: 'M12 2L3 7v10l9 5 9-5V7zM3 7l9 5 9-5M12 12v10',
    points3d: 'M5 7h.01M9 4h.01M14 5h.01M19 8h.01M7 12h.01M12 10h.01M17 13h.01M5 17h.01M10 16h.01M14 19h.01M19 18h.01',
    lane: 'M8 3L4 21M16 3l4 18M12 4v3M12 11v3M12 18v3',
  };
  const groups = [
    { name: 'All', match: (_t: any) => true },
    { name: 'My turn', match: myTurn },
    { name: 'To fix', match: (t: any) => t.state === 'rework' && t.role === 'annotator' },
    { name: 'Accepted', match: (t: any) => t.state === 'accepted' },
  ];
  // A cancelled task is not in anyone's own list.
  const { cancelled: _cancelled, unassigned: _unassigned, ...OWN_STATES } = STATES;
  const filtered = computed(() => tasks.value.filter(t => groups[group.value].match(t)
    && (!kind.value || t.kind === kind.value) && (!status.value || t.state === status.value) && (!round.value || waits(t, round.value))
    && found(query.value, '#' + t.task_id, t.project_name, t.source_key, KINDS[t.kind], t.note || '')));
  const list = ref<HTMLElement>();
  const { wanted, pages, page, shown, range } = usePages(filtered);
  kept('vam.my-tasks', { query, kind, status, round, group, wanted });
  watch([query, kind, status, round, group], () => (wanted.value = 1));
  function turn(by: number) {
    wanted.value = page.value + by;
    list.value?.scrollIntoView({ block: 'start' });
  }
  function reset() { query.value = kind.value = status.value = round.value = ''; group.value = 0; }
  async function load() {
    if (busy.value) return;
    busy.value = true;
    error.value = '';
    try {
      tasks.value = await listTasks();
    } catch (e) { error.value = vamMessage(e); }
    finally { busy.value = false; }
  }
  onMounted(async () => {
    whoAmI().then((me) => (manages.value = abilities(me).manages)).catch(() => {});
    await load();
  });
</script>
