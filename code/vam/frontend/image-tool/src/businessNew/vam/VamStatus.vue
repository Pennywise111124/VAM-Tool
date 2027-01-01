<template>
  <div class="vam-status" v-if="vam">
    <div class="vam-navigation">
      <a class="vam-act" href="/#/vam-tasks/mine">My tasks</a>
      <a class="vam-act" :href="'/#/vam-tasks/' + vam.taskId">Details and issues</a>
      <slot />
      <span role="status" class="vam-feedback" :title="state">{{ state }}</span>
    </div>
    <div class="push">
      <button v-if="vam.canRetake" class="vam-act" :disabled="vam.asking" @click="editor.vam?.retake()">Request edit access</button>
      <button v-if="vam.stale" class="vam-act" @click="reload">Discard changes and reload</button>
      <button class="basic-btn" title="Settings (F2)" data-open="settings" :aria-expanded="settingsOpen" @click="settingsOpen = !settingsOpen"><svg viewBox="0 0 24 24" aria-hidden="true"><path :d="icons.gear" /></svg>Settings</button>
      <button class="basic-btn" @click="showHelp" title="Keyboard shortcuts (?)"><i class="iconfont icon-help"></i>Shortcuts</button>
      <button class="basic-btn" @click="toggle"><i :class="['iconfont', isFullscreen ? 'icon-exitfullscreen' : 'icon-fullscreen']"></i>{{ isFullscreen ? 'Exit full screen' : 'Full screen' }}</button>
      <div id="vam-feedback"></div>
      <button v-if="vam.editing" class="vam-act" title="Save (Ctrl + S)" :disabled="busy || editor.bsState.doing.saving" @click="editor.save()">Save</button>
      <button v-if="vam.editing || pending" class="vam-act submit" title="Save and submit (Ctrl + Enter)" :disabled="busy || editor.bsState.doing.saving" @click="submit">{{ pending ? 'Submit again' : 'Submit' }}</button>
    </div>
    <div class="vam-note" v-if="message" role="alert">{{ message }} <button @click="message = ''">Close</button></div>
  </div>
</template>

<script setup lang="ts">
  import { computed,ref,onMounted,onBeforeUnmount } from 'vue';
  import { useFullscreen } from '@vueuse/core';
  import { v4 as uuid } from 'uuid';
  import { vam as request, vamMessage } from '../../../../shared/vam';
  import { requireReviewers, atFrame, listTasks, myTurn, tools, editorUrl } from '../../../../shared/work';
  import { icons } from '../../../../shared/icons';
  import { settingsOpen } from '../../../../shared/settings';
  import { askBeforeSubmit } from '../../../../shared/quality';
  import { useInjectBSEditor } from '../context';
  import { refreshTab } from '../utils';

  const editor = useInjectBSEditor();
  const vam = computed(() => editor.bsState.vam);
  const { isFullscreen, toggle } = useFullscreen();
  /** The same words as in the 3D editor */
  const state = computed(() => {
    const { taskId, editing, message: why, unconfirmed, savedAt } = vam.value!;
    const saved = editor.bsState.doing.saving ? 'Saving' : unconfirmed ? 'Not confirmed' : editor.needSave() ? 'Unsaved' : savedAt ? 'Saved at ' + savedAt : '';
    return ['Task ' + taskId, editing ? 'Editing' : 'View only' + (why ? ' · ' + why : ''), saved].filter(Boolean).join(' · ');
  });

  const busy = ref(false);
  const pending = ref<{task_rev:number; client_op:string; lease_id:string; reason?:string}>();
  const message = ref('');
  const showHelp = () => window.dispatchEvent(new Event('vam-help'));
  async function submit() {
    const session = editor.vam;
    if (!session || busy.value || (!vam.value?.editing && !pending.value)) return;
    busy.value = true;
    message.value = '';
    try {
      if (!pending.value) {
        if (session.maskInProgress) throw new Error('Finish the stroke or close the polygon before you submit.');
        if (!(await session.save())) return;
        if (!session.state.editing || !session.lease.leaseId || editor.needSave()) {
          throw new Error('The drawing just changed or you lost the edit lock. Check it and save again.');
        }
        await requireReviewers(session.taskId);
        const path = '/tasks/' + session.taskId;
        const [data, feedback] = await Promise.all([request('GET',path+'/annotations?interpolated=true'), request('GET',path+'/issues')]);
        if (feedback.issues.some((i:any) => i.state === 'open')) throw new Error('Answer the open issues before you submit. Open Issues in the top bar.');
        const qc = await askBeforeSubmit(session.taskId,session.task.kind,session.taskRev);
        if (!qc.go) return;
        if (data.task_rev !== session.taskRev || editor.needSave() || !session.state.editing || session.maskInProgress)
          throw new Error('The data has changed. Check it before you submit.');
        const blank = session.task.frames.map((f:any) => f.frame)
          .filter((n:number) => !data.labels.some((l:any) => atFrame(l,n)));
        if (!window.confirm((blank.length ? 'Frames without labels: ' + blank.join(', ') + '.\n' : '') +
          'Submit the saved version and go to the next task?')) return;
        pending.value = {task_rev:session.taskRev,lease_id:session.lease.leaseId,client_op:uuid(),...(qc.reason ? {reason:qc.reason} : {})};
        session.readOnly('Submitting',false);
      }
      try {
        await request('POST','/tasks/'+session.taskId+'/submit',pending.value);
      } catch (e:any) {
        if (e.uncertain) {
          message.value = 'The submission was not confirmed. Click Submit again to check.';
          return;
        }
        pending.value = undefined;
        await session.lease.release();
        session.readOnly('Reload the page to check the state',false);
        throw e;
      }
      pending.value = undefined;
      session.readOnly('Submitted',false);
      await session.lease.release();
      const tasks = await listTasks();
      const next = tasks.find(t => t.role === 'annotator' && myTurn(t) && tools[t.kind] && String(t.task_id) !== session.taskId);
      location.assign(next ? editorUrl(next) : '/#/vam-tasks/mine');
    } catch (e) {
      message.value = vamMessage(e);
    } finally { busy.value = false; }
  }
  function keys(e: KeyboardEvent) {
    if (!vam.value || e.isComposing || (e.target as HTMLElement)?.closest('input,textarea,select,[contenteditable=true]')) return;
    if (e.ctrlKey && e.key === 'Enter' && !e.repeat) { e.preventDefault(); submit(); }
  }
  onMounted(() => window.addEventListener('keydown',keys,true));
  onBeforeUnmount(() => window.removeEventListener('keydown',keys,true));
  function reload() {
    if (!window.confirm('Discard the changes in this tab and reload the latest version?')) return;
    editor.frameChangeToggle(false);
    refreshTab();
  }
</script>

<style lang="less">
  .vam-header .vam-status {
    display: grid;
    grid-template-columns: minmax(0, 1fr) max-content;
    align-items: center;
    flex: 1;
    min-width: 0;
    gap: 12px;
    font: 14px/1.5 -apple-system, 'Segoe UI', Arial, sans-serif;

    .vam-navigation, .push {
      display: flex;
      min-width: 0;
      align-items: center;
      gap: 8px;
    }
    .vam-navigation .data-info { flex: none; padding: 4px 14px; border: 1px solid #3a3a3e63; background: #3a3a3e63; }
    .vam-navigation .header-info-divider { margin: 0 8px; }
    .vam-navigation > a { flex: none; }
    .vam-feedback { overflow: hidden; padding: 3px 8px; border-radius: 6px; background: #1f3d5c; font-size: 13px; text-overflow: ellipsis; }
    .basic-btn { display: flex; flex-direction: column; align-items: center; padding: 0 8px; border: 0; background: transparent; color: #fff; font-size: 14px; line-height: 18px; cursor: pointer; }
    .basic-btn svg { width: 17px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; }
    .basic-btn[aria-expanded='true'] { color: #57ccef; }
    .basic-btn .iconfont { font-size: 16px; line-height: 20px; }
    .push { justify-content: flex-end; }
    #vam-feedback:empty { display: none; }
    .vam-act { margin: 0; padding: 0 12px; font-family: inherit; }
    @media (max-width: 1400px) {
      .vam-act { padding: 0 8px; font-size: 13px; }
    }
    .vam-note {
      position: absolute;
      z-index: 1000;
      top: 58px;
      right: 308px;
      max-width: 600px;
      padding: 12px 16px;
      border: 1px solid #57575c;
      border-radius: 8px;
      background: #1e1f22;
      white-space: normal;
    }
    .vam-note button { margin-left: 8px; border: 0; background: transparent; color: #fff; cursor: pointer; }
  }
</style>
