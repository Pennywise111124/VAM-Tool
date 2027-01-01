<template>
  <main class="vam-work task-review">
    <div class="work-inner">
      <div class="work-row">
        <nav class="actions" aria-label="Back">
          <router-link v-if="task ? task.permission.role : !fromProject" class="btn quiet" to="/vam-tasks/mine">← My tasks</router-link>
          <router-link v-if="task?.permission.manager" class="btn quiet" :to="'/vam-projects/' + task.project_id + '/tasks'">← Project tasks</router-link>
        </nav>
        <div class="actions">
          <router-link v-if="GRID_KINDS.includes(task?.kind)" class="btn quiet" :to="'/vam-tasks/grid?tasks=' + taskId">Labels by class</router-link>
          <button :disabled="busy" @click="refresh" :aria-busy="busy">Refresh</button>
        </div>
      </div>
      <p class="notice warn" v-if="error" role="alert">{{ error }} <a v-if="!task" class="btn primary" href="/">Back to home</a></p>
      <p v-if="busy && !task" class="panel empty" role="status">Loading task…</p>
      <section v-if="done" class="next-task" role="status">
        <div>
          <h2>{{ done }}</h2>
          <small v-if="unread">Your other tasks could not be read. Open My tasks to see them.</small>
          <small v-else-if="!next">Nothing else is waiting for you.</small>
        </div>
        <a v-if="next" class="btn primary big" :href="editorUrl(next)">Next task · {{ KINDS[next.kind] }} #{{ next.task_id }}</a>
        <router-link v-else class="btn primary" to="/vam-tasks/mine">Back to the list</router-link>
      </section>
      <template v-if="task">
        <section class="panel task-head" :class="{ returned: task.state === 'rework' }">
          <header class="work-row">
            <div>
              <h1>{{ KINDS[task.kind] || task.kind }} #{{ taskId }} <span class="pill" :class="task.state"><span class="sr-only">Current step: </span>{{ STATES[task.state] || task.state }}</span></h1>
              <p>{{ task.project_name || 'Project #' + task.project_id }} · {{ task.source_key || 'Sequence #' + task.sequence_id }} · Frames {{ task.first_idx }}–{{ task.last_idx }} · Version {{ task.task_rev }}</p>
              <small>Your role: {{ [ROLES[task.permission.role], task.permission.manager && ROLES.manager].filter(Boolean).join(', ') || 'View only' }}</small>
              <p class="plan"><PlanMarks :task="task" /><span v-if="task.progress" :title="PROGRESS_HELP">{{ progressText(task) }}<template v-if="task.progress.saved_at"> · Saved {{ localTime(task.progress.saved_at) }}</template></span></p>
            </div>
            <a v-if="tool" class="btn" :class="{ primary: !done, big: canEdit || myTurn }" :href="tool">{{ canEdit ? 'Open editor' : myTurn ? 'Open to review' : 'View labels' }}</a>
          </header>
          <p v-if="task.note" class="task-note"><strong>Note</strong> {{ task.note }}</p>
          <dl class="holders" aria-label="People of this task">
            <div v-for="r in ['annotator', 'review1', 'review2']" :key="r" :class="{ now: r === holding }">
              <dt>{{ ROLES[r] }}</dt><dd>{{ task.people[r]?.nickname || 'Nobody yet' }}<small v-if="r === holding && task.people[r]">Has the task now</small></dd>
            </div>
          </dl>
          <div v-if="canEdit" class="work-row decide">
            <p>{{ open.length ? 'Answer the open issues before you submit.' : 'When you are done, submit the last saved version for review.' }}</p>
            <button :disabled="busy || !!open.length" @click="confirmSubmit">Submit</button>
          </div>
          <div v-else-if="myTurn" class="decide">
            <div class="work-row">
              <p>{{ blocking.length ? 'You cannot approve yet. Issues to handle: ' + blocking.length + '.' : 'If the labels are good, move the task on.' }}</p>
              <button :disabled="busy || !!blocking.length" @click="confirmApproval">{{ task.state === 'review2' ? 'Accept' : 'Approve review 1' }}</button>
            </div>
            <div class="work-row">
              <label class="grow">Reason for returning<input v-model.trim="reason" :disabled="busy || !canReturn" :placeholder="canReturn ? '' : 'Report an issue in this round first'" /></label>
              <button class="danger" :disabled="busy || !reason || !canReturn" @click="step('return', { reason })">Return task</button>
            </div>
          </div>
          <div v-else-if="task.state === 'accepted' && task.permission.manager" class="work-row decide">
            <label class="grow">Reason for reopening the task<input v-model.trim="reason" :disabled="busy" /></label>
            <button :disabled="busy || !reason" @click="step('reopen', { reason })">Reopen task</button>
          </div>
          <div v-else-if="task.state === 'cancelled'" class="work-row decide">
            <label v-if="task.permission.manager" class="grow">Reason for restoring the task<input v-model.trim="reason" :disabled="busy" /></label>
            <p v-else>A manager cancelled this task. There is nothing to do here.</p>
            <button v-if="task.permission.manager" :disabled="busy || !reason" @click="step('restore', { reason })">Restore task</button>
          </div>
          <ol v-if="task.state !== 'cancelled'" class="steps" aria-label="Progress">
            <li v-for="(name, i) in STAGES" :key="name" :class="{ done: i < stage || stage === 3, now: i === stage && stage < 3 }" :aria-current="i === stage ? 'step' : undefined">{{ name }}</li>
          </ol>
        </section>
        <div class="review-grid">
          <section class="panel">
            <div class="work-row">
              <h2>Issues ({{ issues.length }})</h2>
              <strong v-if="open.length" class="pill open">{{ open.length }} open</strong>
            </div>
            <form v-if="myTurn" class="comment-form" @submit.prevent="report">
              <label>What needs to change?<textarea v-model.trim="comment" required rows="2"></textarea></label>
              <small>Choose an object on the frame, or enter X and Y where a label is missing.</small>
              <div class="form-grid">
                <label>Frame<input v-model.number="frame" @input="labelId = ''"  type="number" :min="task.first_idx" :max="task.last_idx" required /></label>
                <label v-if="labelError">Label ID<input v-model.trim="labelId" /></label>
                <label v-else>Object on the frame<select v-model="labelId" style="width:100%">
                  <option value="">Position X, Y</option>
                  <option v-for="item in available" :value="item.id" :key="item.id">{{ item.track || item.class }} · {{ item.data.camera }} · {{ item.id }}</option>
                </select></label>
                <label>X<input v-model.number="x" type="number" step="any" :required="!labelId" :disabled="!!labelId" /></label>
                <label>Y<input v-model.number="y" type="number" step="any" :required="!labelId" :disabled="!!labelId" /></label>
              </div>
              <small v-if="labelError" class="notice warn" role="alert">{{ labelError }}</small>
              <p v-if="labelId" style="overflow-wrap:anywhere">Label ID {{ labelId }}</p>
              <button :disabled="busy || !comment">Report issue</button>
            </form>
            <p class="empty" v-if="!issues.length">No issues for this task yet.</p>
            <article class="issue" v-for="issue in ordered" :class="{ shut: issue.state === 'closed' }" :key="issue.issue_id">
              <div class="work-row">
                <strong>#{{ issue.issue_id }} · Round {{ issue.round }} · Frame {{ issue.anchor.frame }}</strong>
                <span class="pill" :class="issue.state">{{ ISSUE_STATES[issue.state] }}</span>
              </div>
              <a v-if="tool" class="btn quiet" :href="tool + '&frame=' + issue.anchor.frame + '&label=' + encodeURIComponent(issue.anchor.label_id || '') + spotOf(issue.anchor)">Open frame {{ issue.anchor.frame }}</a>
              <small v-if="issue.anchor.label_id">Label {{ issue.anchor.label_id }}</small>
              <small v-else-if="issue.anchor.position">Position ({{ issue.anchor.position.x }}, {{ issue.anchor.position.y }}{{ issue.anchor.position.z == null ? '' : ', ' + issue.anchor.position.z }})</small>
              <p v-for="(message, index) in issue.messages" :key="index">{{ message.body }}</p>
              <div class="actions" v-if="canEdit && issue.state === 'open'">
                <input v-model.trim="replies[issue.issue_id]" :disabled="busy" aria-label="Answer" placeholder="Write an answer…" />
                <button :disabled="busy || !replies[issue.issue_id]" @click="answer(issue)">Answer</button>
              </div>
              <div class="actions" v-if="myTurn && task.state === 'review' + issue.round">
                <input v-model.trim="replies[issue.issue_id]" :disabled="busy" aria-label="Reviewer comment" placeholder="Comment on this issue…" />
                <button v-if="issue.state !== 'closed'" :disabled="busy" @click="onIssue(issue, 'close')">Close issue</button>
                <button v-if="issue.state !== 'open'" :disabled="busy || !replies[issue.issue_id]" :title="replies[issue.issue_id] ? '' : 'Write what is still wrong first'" @click="onIssue(issue, 'reopen')">Reopen issue</button>
              </div>
            </article>
          </section>
          <aside>
            <details v-if="task.permission.manager && !['accepted', 'cancelled'].includes(task.state)" class="panel fold">
              <summary><h2>Cancel this task</h2></summary>
              <p>It leaves everyone's list. Labels and history stay, and you can restore it.</p>
              <label>Reason<input v-model.trim="cancelReason" maxlength="500" placeholder="For example: created twice" /></label>
              <button class="danger" :disabled="busy || !cancelReason" @click="cancelTask">Cancel task</button>
            </details>
            <details class="panel fold" :open="!!snapshots.length">
              <summary><h2>Accepted versions ({{ snapshots.length }})</h2></summary>
              <small v-if="!snapshots.length">No accepted versions yet.</small>
              <details v-for="item in snapshots" :key="item.rev" class="event">
                <summary>Version {{ item.rev }} · {{ localTime(item.at) }}</summary>
                <small>{{ item.digest }}</small>
              </details>
            </details>
            <details class="panel fold" open>
              <summary><h2>History</h2></summary>
              <small v-if="!busy && !historyRows.length">No activity yet.</small>
              <div class="event-list" tabindex="0">
                <div class="event" v-for="event in historyRows" :key="event.id">
                  <strong>{{ ACTIONS[event.action] || event.action }}{{ event.count > 1 ? " × " + event.count : "" }} · Version {{ event.task_rev }}</strong>
                  <small>{{ localTime(event.at) }} · {{ event.actor_name || actorName(event.actor) }}</small>
                  <p v-if="event.reason">{{ event.reason }}</p>
                </div>
              </div>
            </details>
          </aside>
        </div>
      </template>
    </div>
  </main>
</template>

<script lang="ts" setup>
  import { computed, onMounted, ref } from 'vue';
  import { useRoute } from 'vue-router';
  import { getToken } from '/@/utils/auth';
  import { VamLease, setVamToken, vam, vamMessage } from '../../../../shared/vam';
  import { TOOLS, STATES, ISSUE_STATES, KINDS, ROLES, ACTIONS, localTime } from './names';
  import { crumb } from './crumb';
  import PlanMarks from './PlanMarks.vue';
  import { PROGRESS_HELP, progressText } from './lists';
  import { GRID_KINDS } from './crops';
  import './workspace.less';
  import { askBeforeSubmit } from '../../../../shared/quality';
  import { atFrame, editorUrl, listTasks, myTurn as isMine } from '../../../../shared/work';

  const route = useRoute();
  const taskId = String(route.params.id), fromProject = !!route.params.project;
  crumb.value = '';
  const task = ref<any>();
  const issues = ref<any[]>([]);
  const events = ref<any[]>([]);
  const snapshots = ref<any[]>([]);
  const error = ref('');
  const busy = ref(false);
  const reason = ref('');
  const replies = ref<Record<string, string>>({});
  const comment = ref('');
  const cancelReason = ref('');
  /** The role that has to act now */
  const holding = computed(() => (['annotating', 'rework'].includes(task.value.state) ? 'annotator' : task.value.state));
  function cancelTask() {
    const editor = task.value.lease_owner && (task.value.lease_owner_name || 'Someone');
    if (window.confirm('Cancel this task?' + (editor ? ' ' + editor + ' has it open, and changes not saved yet will be lost.' : ' Whoever has it open now loses the changes not saved yet.')))
      step('cancel', { reason: cancelReason.value }).then(() => { if (task.value.state === 'cancelled') cancelReason.value = ''; });
  }
  function confirmSubmit() {
    if (window.confirm('Submit the saved version for review? You will not be able to edit it for now.')) submit();
  }
  function confirmApproval() {
    if (window.confirm(task.value.state === 'review2' ? 'Accept the saved version?' : 'Approve the saved version for review 1?')) step('approve');
  }
  const frame = ref<number>();
  const labelId = ref('');
  const x = ref<number>();
  const y = ref<number>();
  const canEdit = computed(() => task.value.permission.can_edit);
  const myTurn = computed(() => task.value.state === task.value.permission.role);
  const labels = ref<any[]>([]);
  const labelError = ref('');
  const available = computed(() => labels.value.filter(label => atFrame(label, Number(frame.value))));
  /** Issues that still need someone come first. */
  const ordered = computed(() => [...issues.value].sort((a, b) => Number(a.state === 'closed') - Number(b.state === 'closed')));
  const STAGES = ['Labeling', 'Review 1', 'Review 2', 'Accepted'];
  const stage = computed(() => ({ annotating: 0, rework: 0, review1: 1, review2: 2, accepted: 3 }[task.value.state as string] ?? -1));
  const open = computed(() => issues.value.filter(i => i.state === 'open'));
  const blocking = computed(() => issues.value.filter(i => i.state === 'open' ||
    (i.state !== 'closed' && (task.value.state === 'review2' || i.round === 1))));
  const canReturn = computed(() => open.value.some(i => 'review' + i.round === task.value.state));
  function actorName(id: number) {
    const people = task.value.people || {};
    const role = Object.keys(people).find(k => people[k]?.user_id === id);
    return role ? people[role].nickname || ROLES[role] : 'User #' + id;
  }
  const historyRows = computed(() => {
    const rows: any[] = [];
    for (const e of events.value.slice().reverse()) {
      const last = rows[rows.length - 1];
      if (e.action === 'save_labels' && last?.action === e.action && last.actor === e.actor) last.count++;
      else rows.push({ ...e, count: 1 });
    }
    return rows;
  });
  const tool = computed(() => TOOLS[task.value.kind] && `/tool/${TOOLS[task.value.kind]}?vamTaskId=${taskId}`);
  /** The editor of images shows one camera, so the link says which one and where on it. */
  const spotOf = ({ camera, position }: any) => (camera ? '&camera=' + encodeURIComponent(camera) + (position ? `&at=${position.x},${position.y}` : '') : '');
  /** Kept after a lost answer, so pressing the same button again does not write twice */
  let pending: { key: string; clientOp: string; rev: number } | undefined;

  async function load() {
    const path = `/tasks/${taskId}`;
    const answers = await Promise.all([
      vam('GET', path),
      vam('GET', `${path}/issues`),
      vam('GET', `${path}/events`),
      vam('GET', `${path}/snapshots`),
    ]);
    task.value = answers[0];
    crumb.value = `${KINDS[task.value.kind] || 'Task'} #${taskId}`;
    issues.value = answers[1].issues;
    events.value = answers[2];
    snapshots.value = answers[3];
    if (myTurn.value) {
      try {
        labels.value = (await vam('GET', path + '/annotations?interpolated=true')).labels;
        labelError.value = '';
      } catch (e) {
        labels.value = [];
        labelError.value = 'The labels could not be loaded. ' + vamMessage(e);
      }
    }
    if (frame.value === undefined) frame.value = task.value.first_idx;
  }
  async function guarded(work: () => Promise<void>) {
    if (busy.value) return;
    busy.value = true;
    error.value = '';
    try {
      await work();
    } catch (e: any) {
      error.value = e.status === 423 ? 'This task is open for editing in another tab. Save and close that tab, then try again.' : vamMessage(e);
    }
    await load().catch((e) => (error.value = vamMessage(e)));
    busy.value = false;
  }
  async function send(path: string, body: Record<string, any> = {}, extra: Record<string, any> = {}) {
    const key = path + JSON.stringify(body);
    if (pending?.key !== key) {
      pending = { key, clientOp: `${Date.now()}-${Math.random().toString(36).slice(2)}`, rev: task.value.task_rev };
    }
    let result;
    try {
      result = await vam('POST', path, { task_rev: pending.rev, client_op: pending.clientOp, ...body, ...extra });
    } catch (e: any) {
      if (!e.uncertain) pending = undefined;
      throw e;
    }
    pending = undefined;
    // What was typed while the request was on its way stays.
    const about = path.split('/')[2];
    if (path.endsWith('/issues')) {
      if (comment.value === body.body) comment.value = '';
    } else if (path.startsWith('/issues/')) {
      if ((replies.value[about] || '') === body.body) delete replies.value[about];
    }
    else reason.value = '';
    return result;
  }
  /** What just happened, with the next task of the person so they need not go back to the list. */
  const done = ref('');
  const next = ref<any>();
  const unread = ref(false);
  async function passOn(text: string) {
    unread.value = false;
    const tasks = await listTasks().catch(() => ((unread.value = true), []));
    next.value = tasks.find((t) => isMine(t) && TOOLS[t.kind] && String(t.task_id) !== taskId);
    done.value = text;
  }
  const step = (action: string, body = {}) =>
    guarded(async () => {
      const result = await send(`/tasks/${taskId}/${action}`, body);
      if (action === 'approve') await passOn(result.state === 'accepted' ? 'The task was accepted.' : 'The task was sent to review 2.');
      else if (action === 'return') await passOn('Returned to the annotator.');
    });
  const onIssue = (issue: any, action: string) =>
    guarded(() => send(`/issues/${issue.issue_id}/${action}`, { body: replies.value[issue.issue_id] || '' }));
  const report = () =>
    guarded(() =>
      send(`/tasks/${taskId}/issues`, {
        frame: frame.value,
        body: comment.value,
        ...(labelId.value ? { label_id: labelId.value } : { position: { x: x.value, y: y.value } }),
      }),
    );
  /** Submitting and answering need the lease. It fails when the drawing tool is still open, so nothing unsaved is lost. */
  async function withLease(work: (leaseId: string) => Promise<void>) {
    const lease = new VamLease(taskId, () => {});
    await lease.acquire();
    try {
      await work(lease.leaseId);
    } finally {
      await lease.release();
    }
  }
  const submit = () =>
    guarded(async () => {
      const qc = await askBeforeSubmit(taskId, task.value.kind, task.value.task_rev);
      if (!qc.go) throw new Error('Not submitted. Open the task and click Check to see the warnings.');
      await withLease((lease_id) => send(`/tasks/${taskId}/submit`, qc.reason ? { reason: qc.reason } : {}, { lease_id }));
      await passOn('Submitted for review.');
    });
  const answer = (issue: any) =>
    guarded(() =>
      withLease((lease_id) => send(`/issues/${issue.issue_id}/answer`, { body: replies.value[issue.issue_id] || '' }, { lease_id })),
    );
  const refresh = () => guarded(async () => void (done.value = ''));
  onMounted(() => {
    setVamToken(getToken() as string);
    refresh();
  });
</script>
