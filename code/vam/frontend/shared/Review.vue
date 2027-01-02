<template>
  <details open class="feedback" aria-label="Review in the editor">
    <summary>Review {{ round }} · Labels are read-only</summary>
    <div class="body">
    <p v-if="note" role="alert">{{ note }}</p>
    <button v-if="retry" @click="send()" :disabled="busy">Send again</button>
    <button v-if="stopped" @click="reload">Reload</button>
    <fieldset :disabled="blocked">
      <p v-if="!anchor">Click an object or {{ round3d ? 'a LiDAR point' : 'a spot on the image' }} to report an issue.</p>
      <template v-else>
        <small>Frame {{ anchor.frame }} · {{ anchor.camera }} {{ describe(anchor) }}</small>
        <div class="quick" role="group" aria-label="Quick comments">
          <button v-for="q in quick" :key="q" type="button" @click="fill(q)">{{ q }}</button>
        </div>
        <textarea ref="input" v-model.trim="comment" aria-label="What needs to change?" placeholder="What needs to change?" @keydown.ctrl.enter.prevent.stop="create"></textarea>
        <button class="accent" :disabled="!comment" @click="create">Report issue</button>
        <button @click="anchor=null; comment=''">Cancel</button>
      </template>
      <article v-for="i in issues" :key="i.issue_id">
        <button class="jump" @click="$emit('jump',i)">
          #{{ i.issue_id }} · Frame {{ i.anchor.frame }} · {{ i.state==='closed'?'Closed':i.state==='open'?'Open':'Answered' }}
          <small>{{ describe(i.anchor) }}</small>
          <span v-for="(m,n) in i.messages" :key="n">{{ m.body }}</span>
        </button>
        <template v-if="i.round===round">
          <template v-if="again?.id===i.issue_id">
            <textarea v-model.trim="again.text" aria-label="Reason for reopening" placeholder="What is still wrong?"></textarea>
            <button :disabled="!again.text" @click="send('/issues/'+i.issue_id+'/reopen',{body:again.text})">Reopen issue</button>
            <button @click="again=null">Cancel</button>
          </template>
          <template v-else>
            <button v-if="i.state!=='closed'" @click="send('/issues/'+i.issue_id+'/close',{body:''})">Close issue</button>
            <button v-if="i.state!=='open'" @click="again={id:i.issue_id,text:''}">Reopen issue</button>
          </template>
        </template>
      </article>
      <p v-if="comment">Send or cancel the issue you are writing before you approve.</p>
      <p v-else-if="unfinished">Close the issues before you approve.</p>
      <button class="accent" :disabled="unfinished || !!comment" @click="decide('approve')">{{ round===1?'Approve review 1':'Accept' }}</button>
      <p v-if="!canReturn">To return the task, report an issue in this round.</p>
      <textarea v-else v-model.trim="reason" aria-label="Reason for returning" placeholder="Reason for returning"></textarea>
      <button :disabled="!canReturn || !reason || !!comment" @click="decide('return')">Return task</button>
    </fieldset>
    </div>
  </details>
</template>
<script setup lang="ts">
  import { ref, computed, onMounted, nextTick, onBeforeUnmount } from 'vue';
  import { vam, vamMessage } from './vam';
  import { aboutIssue } from './issues';
  import { keepDraft } from './draft';
  import { editorUrl, listTasks, myTurn, tools } from './work';
  const props = defineProps<{session:any; nameOf?:(labelId:string)=>string}>();
  defineEmits(['jump']);
  const session = props.session, task = session.task;
  const path = '/tasks/' + session.taskId;
  const round = task.state === 'review1' ? 1 : 2;
  const round3d = task.kind === 'box3d';
  const issues = ref<any[]>([]), anchor = ref<any>(), input = ref<HTMLTextAreaElement>();
  /** The issue being reopened, which needs a reason */
  const again = ref<any>(null);
  const comment = ref(''), reason = ref(''), note = ref('');
  const retry = ref<any>(), busy = ref(true), stopped = ref(false);
  const blocked = computed(() => busy.value || stopped.value || !!retry.value);
  const canReturn = computed(() => issues.value.some(i=>i.round===round && i.state==='open'));
  const unfinished = computed(() => issues.value.some(i=>i.state==='open' || (i.state!=='closed' && (round===2 || i.round===1))));
  const draft = computed({
    get: () => ({ round, anchor: anchor.value, comment: comment.value, reason: reason.value }),
    set: (d) => { if (d.round === round) { anchor.value = d.anchor; comment.value = d.anchor ? d.comment : ''; reason.value = d.reason; } },
  });
  keepDraft('vam-review-' + session.taskId, draft);
  const reload = () => location.reload();
  /** Common findings, so a reviewer does not type the same text again and again */
  const quick = ['Wrong class', 'Loose or cut-off edges', 'Missing object', 'Not a real object', 'Wrong object number',
    ...(task.kind === 'mask2d' ? ['Mask spills over'] : []), ...(round3d ? ['Wrong heading'] : []), 'Wrong attribute', 'Missing attribute'];
  function fill(text: string) {
    const said = comment.value.split('. ');
    if (!said.includes(text)) comment.value = comment.value ? comment.value + '. ' + text : text;
    input.value?.focus();
  }
  const describe = (a:any) => aboutIssue(a, props.nameOf);
  async function pick(e:Event) {
    if (blocked.value) return;
    const point = (e as CustomEvent).detail;
    if (!point) { note.value='Click closer to a LiDAR point.'; return; }
    if (comment.value && !confirm('Move the issue you are writing to the new spot?')) return;
    anchor.value=point;
    note.value='';
    await nextTick();
    input.value?.focus();
  }
  function publish() {
    window.dispatchEvent(new CustomEvent('vam-issues',{detail:issues.value.filter(i=>i.state!=='closed')}));
  }
  onMounted(async()=>{
    window.addEventListener('vam-anchor',pick);
    try {
      const data=await vam('GET',path+'/issues');
      if (data.state!==task.state || data.task_rev!==session.taskRev) throw new Error('The task has changed. Please reload.');
      issues.value=data.issues;
      publish();
    } catch(e:any) { stopped.value=true; note.value=vamMessage(e); }
    finally { busy.value=false; }
  });
  onBeforeUnmount(()=>window.removeEventListener('vam-anchor',pick));
  function create() {
    if (!comment.value || !anchor.value) return;
    send(path+'/issues',{...anchor.value,body:comment.value});
  }
  function decide(action:string) {
    if (confirm(action==='return'?'Return the task to the annotator?':'Approve and open the next task?'))
      send(path+'/'+action,action==='return'?{reason:reason.value}:{});
  }
  async function send(url?:string, data?:any) {
    if (busy.value || stopped.value || (retry.value && url)) return;
    if (url) retry.value={url,body:{...data,task_rev:session.taskRev,
      client_op:Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-')}};
    if (!retry.value) return;
    busy.value=true;
    note.value='';
    try {
      const op=retry.value;
      const result=await vam('POST',op.url,op.body);
      session.taskRev=result.task_rev;
      retry.value=undefined;
      if (result.issue) {
        const old=issues.value.find(i=>i.issue_id===result.issue.issue_id);
        if (old) { Object.assign(old,result.issue); if (again.value?.id===old.issue_id) again.value=null; }
        else { issues.value.push(result.issue); anchor.value=null; comment.value=''; }
        publish();
        return;
      }
      stopped.value=true;
      reason.value='';
      note.value='Updated. Looking for the next task…';
      const next=(await listTasks()).find(t=>t.role===task.permission.role && myTurn(t) && tools[t.kind] && t.task_id!==task.task_id);
      location.assign(next?editorUrl(next):'/#/vam-tasks/mine');
    } catch(e:any) {
      if (!e.uncertain) retry.value=undefined;
      if ([401,403,423].includes(e.status) || e.code==='STALE_REV') stopped.value=true;
      note.value=(stopped.value && !retry.value && !url?'Check the list again. ':'')+vamMessage(e);
    } finally { busy.value=false; }
  }
</script>
<style scoped>
.feedback span { display: block; margin: 4px 0; }
.feedback fieldset { margin: 0; padding: 0; border: 0; min-width: 0; }
.feedback button { margin: 4px 5px 4px 0; }
.feedback .jump { width: 100%; text-align: left; }
.feedback textarea { min-height: 74px; margin-bottom: 4px; }
.feedback .quick { display: flex; flex-wrap: wrap; gap: 4px; }
.feedback .quick button { margin: 0; padding: 3px 9px; border-radius: 14px; font-size: 13px; }
</style>
