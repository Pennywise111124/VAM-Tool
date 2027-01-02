<template>
  <main class="vam-work label-grid">
    <div class="work-inner">
      <header class="work-row">
        <h1>Labels by class</h1>
        <button :disabled="busy || sending.size > 0" @click="refresh++">Refresh</button>
      </header>
      <p v-if="busy" class="panel empty" role="status">Loading labels…</p>
      <p v-for="note in notes" :key="note" class="notice warn" role="alert">{{ note }}</p>
      <section v-if="items.length" class="panel" aria-label="Filters">
        <div class="actions">
          <select v-model="taskId" aria-label="Task">
            <option value="">All tasks</option>
            <option v-for="id in tasks" :key="id" :value="id">Task #{{ id }}</option>
          </select>
          <select v-model="camera" aria-label="Camera">
            <option value="">All cameras</option>
            <option v-for="name in cameras" :key="name" :value="name">{{ name }}</option>
          </select>
          <select v-model="order" aria-label="Sort by">
            <option value="area">Largest first</option>
            <option value="task">Task number</option>
          </select>
          <button :aria-pressed="only" @click="only = !only">Marked only ({{ markedCount }})</button>
        </div>
        <small>Marks stay in this tab. They are not sent to anyone. Open a label to check it in a new tab.</small>
        <small v-if="storageError" role="alert">Marks will be lost on reload.</small>
        <div class="chips" role="group" aria-label="Class">
          <button v-for="group in groups" :key="group.key" :aria-pressed="current === group"
            @click="selected = group.key">{{ group.name }} <b>{{ group.rows.length }}</b></button>
        </div>
      </section>
      <p v-if="!busy && !current && (items.length || !notes.length)" class="empty" role="status">
        {{ items.length ? 'No labels match the filters.' : 'No visible labels.' }}
      </p>
      <template v-if="current">
        <div class="work-row summary">
          <h2 aria-live="polite">{{ current.name }} ({{ current.rows.length }})</h2>
          <nav v-if="pages > 1" class="actions" aria-label="Pages">
            <button :disabled="page === 1" @click="wanted = page - 1">Previous</button>
            <span>Page {{ page }} of {{ pages }}</span>
            <button :disabled="page === pages" @click="wanted = page + 1">Next</button>
          </nav>
        </div>
        <small v-if="order === 'area' && pages > 1 && current.rows.some(isMask)">Masks are sorted by size on each page.</small>
        <div class="tiles">
          <article v-for="item in displayed" :key="item.key" class="panel" :class="{ marked: marks.has(item.key) }">
            <a :href="item.url" target="_blank" rel="noopener">
              <span class="preview">
                <canvas :ref="el => canvasFor(item.key, el)" v-show="item.ready" role="img"
                  :aria-label="item.name + ' in ' + item.camera"></canvas>
                <small v-if="!item.ready">{{ item.failed ? 'Image unavailable.' : 'Loading…' }}</small>
              </span>
              <strong>{{ item.name }}</strong>
              <small>Task #{{ item.task.task_id }} · {{ item.camera }} · Frame {{ item.frame }}</small>
              <span class="sr-only">Open in a new tab</span>
            </a>
            <button v-if="item.failed" @click="retry(item)">Try again</button>
            <button :aria-pressed="marks.has(item.key)" @click="toggle(item.key)">Looks wrong</button>
            <small v-if="item.reported" role="status">Issue reported.</small>
            <form v-else-if="marks.has(item.key) && canReport(item.task)" @submit.prevent="report(item)">
              <label>Issue<textarea v-model="item.message" rows="3" required :disabled="item.saving || !!item.pending"></textarea></label>
              <small v-if="item.error" role="alert">{{ item.error }}</small>
              <button :disabled="sending.has(item.task.task_id) || !item.message.trim()">
                {{ item.saving ? 'Sending…' : item.pending ? 'Try again' : 'Report issue' }}
              </button>
            </form>
          </article>
        </div>
      </template>
    </div>
  </main>
</template>

<script lang="ts" setup>
  import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue';
  import { useRoute } from 'vue-router';
  import { getToken } from '/@/utils/auth';
  import { setVamToken, vam, vamFile, vamMessage } from '../../../../shared/vam';
  import { editorUrl } from '../../../../shared/work';
  import { GRID_KINDS, area, bestFrame, crop, maskBounds, taskIds } from './crops';
  import type { Bounds } from './crops';
  import { KINDS } from './names';
  import './workspace.less';

  type Task = { task_id: number; task_rev: number; kind: string; state: string; permission: { role: string } };
  type Item = {
    key: string; id: string; name: string; group: string; project: number; title: string; task: Task;
    camera: string; frame: number; url: string; file: string; info?: { width: number; height: number };
    box?: Bounds; size: number; ready?: boolean; failed?: boolean;
    message: string; saving?: boolean; error?: string; reported?: boolean;
    pending?: { client_op: string; task_rev: number; frame: number; label_id: string; body: string };
  };
  const route = useRoute();
  const items = ref<Item[]>([]);
  const notes = ref<string[]>([]);
  const busy = ref(false), refresh = ref(0);
  const taskId = ref<number | ''>(''), camera = ref(''), selected = ref(''), order = ref('area');
  const only = ref(false), wanted = ref(1);
  const storageError = ref(false);
  const marks = reactive(new Set<string>());
  const storageKey = 'vam.grid.marks';
  try {
    for (const key of JSON.parse(sessionStorage.getItem(storageKey) || '[]')) marks.add(key);
  } catch { storageError.value = true; }
  function toggle(key: string) {
    if (!marks.delete(key)) marks.add(key);
    try {
      sessionStorage.setItem(storageKey, JSON.stringify([...marks]));
    } catch { storageError.value = true; }
  }

  const tasks = computed(() => [...new Set(items.value.map(i => i.task.task_id))].sort((a, b) => a - b));
  const cameras = computed(() => [...new Set(items.value.map(i => i.camera))].sort());
  const matching = computed(() => items.value.filter(i => (!taskId.value || i.task.task_id === taskId.value)
    && (!camera.value || i.camera === camera.value)));
  const markedCount = computed(() => matching.value.filter(i => marks.has(i.key)).length);
  const groups = computed(() => {
    const multiple = new Set(matching.value.map(i => i.project)).size > 1;
    const map = new Map<string, { key: string; name: string; rows: Item[] }>();
    for (const i of matching.value) {
      if (only.value && !marks.has(i.key)) continue;
      if (!map.has(i.group)) map.set(i.group, { key: i.group, name: multiple ? i.title + ' · Project #' + i.project : i.title, rows: [] });
      map.get(i.group)!.rows.push(i);
    }
    return [...map.values()].sort((a, b) => b.rows.length - a.rows.length);
  });
  const current = computed(() => groups.value.find(g => g.key === selected.value) || groups.value[0]);
  watch([selected, only, camera, taskId, order], () => wanted.value = 1);
  const pages = computed(() => Math.ceil((current.value?.rows.length || 0) / 60));
  const page = computed(() => Math.min(wanted.value, pages.value));
  const isMask = (i: Item) => !i.box;
  // Keep page membership stable as mask sizes arrive.
  const shown = computed(() => {
    const rows = [...(current.value?.rows || [])];
    rows.sort((a, b) => order.value === 'task' ? a.task.task_id - b.task.task_id
      : (b.box ? area(b.box) : 0) - (a.box ? area(a.box) : 0));
    return rows.slice((page.value - 1) * 60, page.value * 60);
  });
  const displayed = computed(() => order.value === 'task' ? shown.value : [...shown.value].sort((a, b) => b.size - a.size));

  // Keep uncertain operations across Refresh, only for the same review round.
  const reports = new Map<string, true | NonNullable<Item['pending']>>();
  async function readTask(id: number, projects: Map<number, Promise<Map<string, string>>>) {
    const path = '/tasks/' + id;
    const data = await vam('GET', path);
    if (!GRID_KINDS.includes(data.kind))
      throw new Error((KINDS[data.kind] || data.kind) + ' tasks cannot be viewed here yet.');
    const project = data.project_id;
    if (!projects.has(project)) projects.set(project, vam('GET', '/projects/' + project + '/classes')
      .then(r => new Map<string, string>(r.classes.map(c => [c.key, c.name]))).catch(() => new Map()));
    const { labels } = await vam('GET', path + '/annotations');
    const names = await projects.get(project)!;
    const task: Task = { task_id: id, kind: data.kind, task_rev: data.task_rev, state: data.state, permission: data.permission };
    const images = new Map();
    for (const f of data.frames) for (const a of f.assets)
      if (a.asset_key === 'image') images.set(f.frame + ':' + a.sensor_key, a);
    const rows: Item[] = [];
    for (const label of labels) {
      const pick = bestFrame(label);
      if (!pick) continue;
      const { frame, box } = pick, camera = label.data.camera;
      const asset = images.get(frame + ':' + camera);
      const title = names.get(label.class) || label.class;
      const key = id + ':' + label.id;
      const previous = reports.get(task.state + ':' + key);
      const pending = previous === true ? undefined : previous;
      rows.push({
        task, camera, frame, box, size: box ? area(box) : 0, title, project, group: project + ':' + label.class,
        key, id: label.id, name: label.track || label.id,
        file: asset ? '/sequences/' + data.sequence_id + '/files/' + encodeURIComponent(asset.file_key) : '',
        info: asset?.info,
        url: editorUrl(task) + '&frame=' + frame + '&label=' + encodeURIComponent(label.id) + '&camera=' + encodeURIComponent(camera),
        pending, reported: previous === true,
        message: pending?.body || 'Check the class: this does not look like ' + title,
      });
    }
    return rows;
  }

  watch([() => route.query.tasks, refresh], async (next, previous, cleanup) => {
    let stale = false;
    cleanup(() => stale = true);
    busy.value = true;
    items.value = [];
    notes.value = [];
    if (next[0] !== previous?.[0]) {
      selected.value = camera.value = taskId.value = '';
      wanted.value = 1;
    }
    try {
      const ids = taskIds(route.query.tasks);
      setVamToken(getToken() as string);
      const projects = new Map();
      const results = await Promise.allSettled(ids.map(id => readTask(id, projects)));
      if (stale) return;
      const rows: Item[] = [];
      results.forEach((r, index) => {
        if (r.status === 'fulfilled') {
          for (const row of r.value) rows.push(row);
        } else notes.value.push('Task #' + ids[index] + ' · ' + vamMessage(r.reason));
      });
      items.value = rows;
    } catch (e) { notes.value.push(vamMessage(e)); }
    finally { if (!stale) busy.value = false; }
  }, { immediate: true });

  const sending = reactive(new Set<number>());
  const canReport = (t: Task) => ['review1', 'review2'].includes(t.state) && t.permission.role === t.state;
  async function report(i: Item) {
    const t = i.task;
    if (!canReport(t) || sending.has(t.task_id) || i.reported || !i.message.trim()) return;
    sending.add(t.task_id);
    i.saving = true;
    i.error = '';
    i.pending ??= {
      client_op: Date.now() + '-' + Math.random().toString(36).slice(2), task_rev: t.task_rev,
      frame: i.frame, label_id: i.id, body: i.message.trim(),
    };
    const key = t.state + ':' + i.key;
    reports.set(key, i.pending);
    try {
      const result = await vam('POST', '/tasks/' + t.task_id + '/issues', i.pending);
      t.task_rev = Math.max(t.task_rev, result.task_rev);
      i.reported = true;
      reports.set(key, true);
      i.pending = undefined;
    } catch (e: any) {
      if (!e.uncertain) {
        reports.delete(key);
        i.pending = undefined;
      }
      i.error = e.uncertain ? 'No reply. Try again to confirm.'
        : e.status === 423 ? 'This task is open for editing. Try again later.' : vamMessage(e);
    } finally {
      i.saving = false;
      sending.delete(t.task_id);
    }
  }

  const canvases = new Map<string, HTMLCanvasElement>();
  function canvasFor(key: string, el: unknown) {
    if (el instanceof HTMLCanvasElement) canvases.set(key, el);
    else canvases.delete(key);
  }

  async function readMask(i: Item) {
    const png = await vamFile('/tasks/' + i.task.task_id + '/annotations/' + encodeURIComponent(i.id) + '/mask');
    const bitmap = await createImageBitmap(png);
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d')!;
    try {
      canvas.width = bitmap.width;
      canvas.height = bitmap.height;
      ctx.drawImage(bitmap, 0, 0);
    } finally { bitmap.close(); }
    const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const box = maskBounds(pixels.data, canvas.width);
    for (let p = 0; p < pixels.data.length; p += 4) {
      pixels.data[p + 3] = pixels.data[p] ? 100 : 0;
      pixels.data[p] = 0;
    }
    ctx.putImageData(pixels, 0, 0);
    return { canvas, box };
  }

  async function draw(i: Item, file: Blob, width: number, height: number, version: number) {
    const mask = isMask(i) ? await readMask(i) : undefined;
    if (version !== generation) return;
    const box = mask?.box || i.box!;
    const r = crop(box, width, height);
    const scale = Math.min(400 / r.w, 288 / r.h);
    const w = Math.max(1, Math.round(r.w * scale)), h = Math.max(1, Math.round(r.h * scale));
    const bitmap = await createImageBitmap(file, r.x, r.y, r.w, r.h, { resizeWidth: w, resizeHeight: h });
    try {
      if (version !== generation) return;
      const canvas = canvases.get(i.key)!;
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext('2d')!;
      ctx.drawImage(bitmap, 0, 0, w, h);
      if (mask) ctx.drawImage(mask.canvas, r.x, r.y, r.w, r.h, 0, 0, w, h);
      const x = r.left * w / r.w, y = r.top * h / r.h;
      ctx.strokeStyle = '#54ffef';
      ctx.shadowColor = '#000';
      ctx.shadowBlur = 3;
      ctx.lineWidth = 2;
      ctx.strokeRect(x, y, Math.max(3, r.right * w / r.w - x), Math.max(3, r.bottom * h / r.h - y));
      i.size = area(box);
      i.ready = true;
    } finally { bitmap.close(); }
  }

  // One job per file. A slot stays occupied until even a stale request settles.
  let generation = 0, active = 0;
  const queue = new Map<string, Item[]>();
  async function loadImage(rows: Item[], version: number) {
    const first = rows[0];
    try {
      if (!first.file) throw new Error('Missing image');
      const file = await vamFile(first.file);
      if (version !== generation) return;
      let { width, height } = first.info || { width: 0, height: 0 };
      if (!width || !height) {
        const bitmap = await createImageBitmap(file);
        width = bitmap.width;
        height = bitmap.height;
        bitmap.close();
      }
      const failed: Item[] = [];
      for (const i of rows) {
        if (version !== generation) return;
        try { await draw(i, file, width, height, version); }
        catch { failed.push(i); }
      }
      if (version === generation) failed.forEach(i => i.failed = true);
    } catch {
      if (version === generation) rows.forEach(i => i.failed = true);
    }
  }
  function pump() {
    while (active < 4 && queue.size) {
      const rows = queue.values().next().value as Item[];
      queue.delete(rows[0].file);
      active++;
      loadImage(rows, generation).finally(() => { active--; pump(); });
    }
  }
  function retry(i: Item) {
    const rows = shown.value.filter(row => row.file === i.file && row.failed);
    rows.forEach(row => row.failed = false);
    if (rows.length) queue.set(i.file, rows);
    pump();
  }
  function stop() {
    generation++;
    queue.clear();
  }
  watch(shown, rows => {
    stop();
    for (const i of rows) {
      i.ready = i.failed = false;
      if (!queue.has(i.file)) queue.set(i.file, []);
      queue.get(i.file)!.push(i);
    }
    pump();
  }, { flush: 'post' });
  onBeforeUnmount(stop);
</script>

<style lang="less">
  .vam-work.label-grid {
    --page: #f5f5f7;
    --surface: #fff;
    background: var(--page);
    overflow-wrap: anywhere;
    &, * { box-sizing: border-box; min-width: 0; }
    .panel, select, textarea, button { color: var(--ink); background: var(--surface); border-color: var(--line); }
    button, select { max-width: 100%; white-space: normal; }
    button:hover:not([aria-pressed=true]) { background: #eefaf7; color: var(--teal); border-color: var(--teal); }
    button[aria-pressed=true], .chips button[aria-pressed=true] {
      background: var(--teal); color: var(--surface); border-color: var(--teal);
    }
    .summary { margin: 18px 0 8px; }
    .tiles {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(min(100%, 176px), 1fr));
      gap: 12px;
      align-items: start;
    }
    article.panel {
      margin: 0;
      padding: 9px;
      border-radius: 12px;
      &.marked { border-color: var(--teal); }
      > * + *, form button { margin-top: 8px; }
      button { width: 100%; padding: 5px; min-height: 34px; }
      a { display: block; color: inherit; }
      a:hover strong { text-decoration: underline; }
    }
    .preview {
      display: grid;
      grid-template-rows: minmax(0, 1fr);
      place-items: center;
      background: var(--page);
      aspect-ratio: 4 / 3;
      border-radius: 6px;
      margin-bottom: 6px;
      canvas { min-height: 0; width: 100%; height: 100%; object-fit: contain; }
    }
    @media (max-width: 480px) {
      .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
      section.panel { padding: 12px; }
    }
  }
  html[data-theme='dark'] .vam-work.label-grid {
    --page: #141414;
    --surface: #222;
    --ink: #f5f5f7;
    --muted: #bcbcc4;
    --line: #535359;
    --teal: #66dcc9;
    color-scheme: dark;
    .notice.warn { color: #ffcfad; background: #492c20; }
  }
</style>
