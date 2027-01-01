<template>
  <Teleport v-if="mounted && supported" to="#vam-feedback">
    <button
      ref="trigger"
      type="button"
      class="vam-act"
      aria-controls="vam-quality-panel"
      :aria-expanded="open"
      :disabled="busy"
      @click="check"
    >
      {{ busy ? 'Checking…' : 'Check' }}
    </button>
  </Teleport>

  <Teleport v-if="mounted && supported" to="body">
    <section
      v-show="open"
      id="vam-quality-panel"
      class="vam-side vam-drop quality"
      aria-labelledby="vam-quality-title"
      :aria-busy="busy"
      :style="{ right: right + 'px' }"
      @keydown.stop
    >
      <header class="row">
        <strong id="vam-quality-title">Automatic check</strong>
        <button
          ref="closeButton"
          type="button"
          aria-label="Close automatic check"
          title="Close (Esc)"
          @click="close()"
        >×</button>
      </header>

      <div class="body">
        <p>Checks the saved version</p>

        <p v-if="busy" role="status">Checking labels…</p>

        <template v-else-if="error">
          <p role="alert">{{ error }}</p>
          <button type="button" @click="check">Try again</button>
        </template>

        <template v-else-if="result">
          <p v-if="stale" class="warn" role="status">
            Labels changed since this check
          </p>

          <button type="button" @click="check">Check again</button>

          <p v-if="!groups.length" role="status">No warnings</p>
          <p v-else role="status">
            {{ result.findings.length }}
            {{ result.findings.length === 1 ? 'warning' : 'warnings' }}.
            Check whether these labels are correct.
          </p>

          <details v-if="result.unchecked_frames.length">
            <summary>
              Motion not checked ({{ result.unchecked_frames.length }})
            </summary>
            <div class="body">
              <p>Vehicle pose is missing on these frames.</p>
              <p>{{ result.unchecked_frames.join(', ') }}</p>
            </div>
          </details>

          <article v-for="group in groups" :key="group.key" class="card">
            <div class="body">
              <strong>{{ names[group.code] }}</strong>
              <span :title="group.track || group.label_id">
                · {{ shortTrack(group.track, group.label_id) }}
              </span>
              <small>
                {{ group.frames.length }}
                {{ group.frames.length === 1 ? 'frame' : 'frames' }}
              </small>

              <p>{{ group.messages[0] }}</p>

              <details v-if="group.messages.length > 1">
                <summary>
                  More messages ({{ group.messages.length - 1 }})
                </summary>
                <div class="body">
                  <p v-for="message in group.messages.slice(1)" :key="message">
                    {{ message }}
                  </p>
                </div>
              </details>

              <div
                class="frames"
                role="group"
                :aria-label="names[group.code] + ' frames'"
              >
                <button
                  v-for="finding in group.frames"
                  :key="finding.frame"
                  type="button"
                  :title="finding.message"
                  :aria-label="frameLabel(finding)"
                  @click="jump(finding)"
                >
                  {{ finding.frame }}
                </button>
              </div>
            </div>
          </article>
        </template>
      </div>
    </section>
  </Teleport>
</template>

<script setup lang="ts">
  import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
  import { vamMessage } from './vam';
  import { checkQuality, groupFindings, kinds, names } from './quality';
  import type { Finding, Quality } from './quality';

  const props = defineProps<{ session: any }>();
  const emit = defineEmits(['jump']);

  const mounted = ref(false);
  const open = ref(false);
  const busy = ref(false);
  const error = ref('');
  const result = ref<Quality>();
  const revision = ref<number>();
  const right = ref(12);
  const trigger = ref<HTMLButtonElement>();
  const closeButton = ref<HTMLButtonElement>();

  const supported = computed(() => kinds.includes(props.session?.task?.kind));
  const groups = computed(() => groupFindings(result.value?.findings || []));
  const stale = computed(() =>
    !!result.value && revision.value !== result.value.task_rev
  );

  let requestId = 0;

  function shortTrack(track: string | null, labelId: string) {
    const name = String(track || labelId);
    return '#' + (name.length > 10 ? '…' + name.slice(-6) : name);
  }

  function frameLabel(finding: Finding) {
    const camera = finding.camera ? ', ' + finding.camera : '';
    return `Go to frame ${finding.frame}${camera}. ${finding.message}`;
  }

  function jump({ frame, camera, label_id }: Finding) {
    emit('jump', { anchor: { frame, camera, label_id } });
  }

  function refresh() {
    revision.value = props.session?.taskRev;
  }

  function position() {
    const rect = trigger.value?.getBoundingClientRect();
    if (!rect) return;

    const width = window.innerWidth;
    // Next to the list of objects, so both can be read. Without a list it lies under its button.
    const list = document.querySelector('.vam-inspector, .cloud-panel')?.getBoundingClientRect();
    const edge = list?.width ? width - list.left + 8 : width - rect.right;
    right.value = Math.max(8, Math.min(edge, width - 348));
  }

  function close(restoreFocus = true) {
    if (!open.value) return;

    ++requestId;
    open.value = false;
    busy.value = false;

    if (restoreFocus) nextTick(() => trigger.value?.focus());
  }

  async function check() {
    if (busy.value || !supported.value) return;

    const id = ++requestId;
    const taskId = props.session.taskId;

    busy.value = true;
    error.value = '';
    result.value = undefined;
    open.value = true;
    refresh();
    position();

    window.dispatchEvent(new CustomEvent('vam-quality-open'));

    nextTick(() => {
      if (open.value && id === requestId) closeButton.value?.focus();
    });

    try {
      const data = await checkQuality(taskId);
      if (id !== requestId || taskId !== props.session.taskId) return;

      result.value = data;
      refresh();
    } catch (e) {
      if (id === requestId) error.value = vamMessage(e);
    } finally {
      if (id === requestId) busy.value = false;
    }
  }

  function key(e: KeyboardEvent) {
    if (!open.value || e.isComposing || e.key !== 'Escape') return;

    e.preventDefault();
    e.stopPropagation();
    close();
  }

  function feedbackClick(e: MouseEvent) {
    if (e.target instanceof Element && e.target.closest('[data-open="feedback"]')) {
      close(false);
    }
  }

  // The image editor also keeps a reactive copy of the revision.
  watch(() => props.session?.state?.taskRev, refresh);
  watch(() => props.session?.taskRev, refresh);

  watch(() => props.session?.taskId, () => {
    close(false);
    result.value = undefined;
    error.value = '';
    refresh();
  });

  const events = ['vam-labels-loaded', 'vam-refresh', 'vam-issues'];

  onMounted(() => {
    mounted.value = true;
    refresh();

    events.forEach(name => window.addEventListener(name, refresh));
    window.addEventListener('vam-quality-check', check);
    window.addEventListener('resize', position);
    window.addEventListener('keydown', key, true);
    window.addEventListener('click', feedbackClick, true);
  });

  onBeforeUnmount(() => {
    ++requestId;
    events.forEach(name => window.removeEventListener(name, refresh));
    window.removeEventListener('vam-quality-check', check);
    window.removeEventListener('resize', position);
    window.removeEventListener('keydown', key, true);
    window.removeEventListener('click', feedbackClick, true);
  });
</script>

<style scoped>
.vam-side.vam-drop.quality {
  max-width: calc(100vw - 16px);
  box-sizing: border-box;
}
.quality header {
  margin: 0;
  padding: 6px 10px;
  background: #1e1f22;
}
.quality header button {
  font-size: 20px;
  line-height: 1;
}
.quality .card,
.quality details {
  margin-top: 8px;
}
.quality p,
.quality small {
  color: #d6d8df;
}
.quality .warn,
.quality [role='alert'] {
  color: #ffbd8b;
}
.quality .frames {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 8px;
}
.quality .frames button {
  min-width: 34px;
}
</style>
