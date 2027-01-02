<template>
  <aside class="cloud-panel pc-editor-operation">
    <Teleport to="#vam-actions">
      <button v-if="!editable && !pending && session.task.permission.can_edit && !session.lease.leaseId && session.part?.ready!==false && editor.bsState.vamMessage"
        class="vam-act quiet" :disabled="busy" @click="retake">Request edit access</button>
      <button v-if="editable" class="vam-act" title="Ctrl + S" :disabled="busy || editor.bsState.saving" @click="session.save()">Save</button>
      <button v-if="editable || pending" class="vam-act submit" title="Save and submit (Ctrl + Enter)" :disabled="busy || editor.bsState.saving" @click="submit">{{ pending ? 'Submit again' : 'Submit' }}</button>
    </Teleport>
    <Teleport to="#vam-feedback">
      <button v-if="reviewing || issues.length" class="vam-act" data-open="feedback" :aria-expanded="feedback" @click="feedback=!feedback">{{ reviewing ? 'Review' : 'Issues ('+issues.length+')' }}</button>
    </Teleport>
    <Quality v-if="labelsReady" :session="session" @jump="jump" />
    <!-- Model runs and frame classes of Xtreme1. A task has neither. -->
    <div v-show="false"><Results /><Classification /></div>
    <ResultsBar v-model:filter="filter" :classes="classesHere" :states="STATES" :attributes="attributes" :shown="listed ? listed.size : boxes.length" :total="boxes.length"
      :hidden="all(id=>session.tools.isVeiled(id))" :locked="all(id=>session.tools.locks.has(id))" :closed="shut()" :editable="editable"
      @hide="session.tools.veil(ids)" @lock="session.tools.lock(ids)" @collapse="list?.toggle(shut())" />
    <Instance ref="list" class="instances" :listed="listed" :order="filter.order" @click.capture="anchor" @dblclick="zoom">
      <template v-if="editable" #tool="{ id }"><LockIcon :on="session.tools.locks.has(id)" @click.stop="session.tools.lock([id])" /></template>
      <template v-if="editable" #class-tool="{ ids }"><LockIcon :on="ids.every(id=>session.tools.locks.has(id))" many @click.stop="session.tools.lock(ids)" /></template>
      <template #note="{ id }"><small class="note">{{ noteOf(id) }}</small></template>
      <template #detail="{ id }">
        <div v-for="box in boxOf(id)" :key="box.uuid" class="vam-side flat detail">
          <p v-if="Math.min(box.scale.x,box.scale.y,box.scale.z) <= 0.201" class="warn">Very small box. Check that it was not a wrong click.</p>
          <ObjectCard :tools="session.tools.of(box)" :data="box.userData" kind="box3d" :classes="state.classTypes" :class-id="box.userData.classId"
            :editable="editable" :frame="number" :revision="tick" @go="go($event,id)" @changed="update" @class="changeClass(box,$event)" />
        </div>
      </template>
    </Instance>
    <ObjectMenu v-for="box in boxOf(menu.track)" :key="'menu'+box.uuid" :x="menu.x" :y="menu.y" :title="nameOf(box)" :color="colorOf(box)" :note="flags(box)" @close="menu.track=''">
      <ObjectCard :tools="session.tools.of(box)" :data="box.userData" kind="box3d" :classes="state.classTypes" :class-id="box.userData.classId"
        :editable="editable" :frame="number" :revision="tick" eye @go="go($event,menu.track)" @changed="update" @class="changeClass(box,$event)" />
    </ObjectMenu>
    <Teleport to="body">
    <div v-show="feedback" class="vam-side vam-drop" :style="{right:dropRight+'px'}">
    <Review v-if="reviewing && labelsReady" :session="session" :name-of="nameOfLabel" @jump="jump" />
    <details v-if="!reviewing && issues.length" open>
      <summary>Issues ({{ issues.length }})</summary>
      <div class="body" v-for="issue in issues" :key="issue.issue_id">
        <button class="cloud-row" @click="jump(issue)">#{{ issue.issue_id }} · Frame {{ issue.anchor.frame }} · {{ aboutIssue(issue.anchor, nameOfLabel) }}
          <small v-for="(msg,n) in issue.messages" :key="n">{{ msg.body }}</small>
        </button>
        <template v-if="editable && issue.state==='open'">
          <textarea v-model.trim="texts[issue.issue_id]" :aria-label="'Answer issue ' + issue.issue_id" placeholder="Answer this issue…" :disabled="busy || !!retry"></textarea>
          <button @click="answer(issue)" :disabled="busy || !texts[issue.issue_id] || (!!retry && retry !== issue.issue_id)">Answer</button>
        </template>
      </div>
    </details>
    </div>
    </Teleport>
  </aside>
</template>
<script setup lang="ts">
  import { computed, onMounted, onBeforeUnmount, ref, watch } from 'vue';
  import { useInjectEditor } from '../state';
  import Event from '../packages/pc-editor/config/event';
  import * as THREE from 'three';
  import { Box, Image2DRenderView, MainRenderView, SelectAction, SideRenderView } from 'pc-render';
  import { vam, vamMessage } from '../../../shared/vam';
  import { aboutIssue } from '../../../shared/issues';
  import { requireReviewers, Reply, listTasks, editorUrl, myTurn, atFrame, tools, viewOnly } from '../../../shared/work';
  const editor=useInjectEditor(), state=editor.state, session=editor.vam!;
  const busy=ref(false), tick=ref(0);
  const tell=(text:string)=>editor.showMsg('warning',text);
  /** Issues and the review lie next to this panel, which shows the results only. */
  const feedback=ref(false), dropRight=ref(0);
  const closeFeedback=()=>{feedback.value=false};
  onMounted(()=>window.addEventListener('vam-quality-open',closeFeedback));
  onBeforeUnmount(()=>window.removeEventListener('vam-quality-open',closeFeedback));
  /** Left of the panel. On a narrow window the panel is hidden and has no place, so the edge of the window counts. */
  function placeDrop(){
    const panel=document.querySelector('.cloud-panel')?.getBoundingClientRect();
    const right=panel?.width?window.innerWidth-panel.left+8:8;
    dropRight.value=Math.max(8,Math.min(right,window.innerWidth-Math.min(340,window.innerWidth-16)-8));
  }
  watch(feedback,placeDrop);
  onMounted(()=>window.addEventListener('resize',placeDrop));
  onBeforeUnmount(()=>window.removeEventListener('resize',placeDrop));
  const pending=ref<any>(), retry=ref(0);
  import Results from '../components/Operation/Results/index.vue';
  import Classification from '../components/Operation/Classification/index.vue';
  import Instance from '../components/Instance/index.vue';
  import ObjectCard from '../../../shared/ObjectCard.vue';
  import ResultsBar from '../../../shared/ResultsBar.vue';
  import LockIcon from '../../../shared/LockIcon.vue';
  import { EMPTY, STATES, isEmpty, matches, sourceNote, united } from '../../../shared/results';
  import ObjectMenu from '../../../shared/ObjectMenu.vue';
  import { onClick, finishTyping } from '../../../shared/stillClick';
  async function go(frame?:number,track?:string) {
    const idx=state.frames.findIndex(f=>session.numberOf(f)===frame);
    if(idx<0||editor.bsState.saving)return;
    await editor.loadFrame(idx);
    if(track)editor.selectByTrackId(track);
  }
  import Review from '../../../shared/Review.vue';
  import Quality from '../../../shared/Quality.vue';
  import { askBeforeSubmit } from '../../../shared/quality';
  // The header and panel mount while the editor is still loading annotations.
  const labelsReady = ref(!!editor.vam?.taskRev);
  /** A save can change how a label was made, which the list and its filter show. */
  function ready() { labelsReady.value = !!editor.vam?.taskRev; tick.value++; }
  onMounted(() => {
    ready();
    window.addEventListener('vam-labels-loaded',ready);
  });
  onBeforeUnmount(()=>window.removeEventListener('vam-labels-loaded',ready));
  const reviewing = computed(() => {
    const t=session?.task;
    return t && t.permission.role===t.state && ['review1','review2'].includes(t.state);
  });
  const flags=(b:any)=>[sourceNote(session.sourceOf(b)),b.userData.single?'Shape':'',session.isComputed(b)?'Filled in':'',b.userData.occluded?'Occluded':'',b.userData.outside?'Outside':'',
    b.userData.group?'Group '+b.userData.group:''].filter(Boolean).join(' · ');
  const issues=ref<any[]>([]), texts=ref<Record<number,string>>({});
  const reply=new Reply();
  const number=computed(()=>state.frames[state.frameIndex] && session.numberOf(state.frames[state.frameIndex]));
  const editable=computed(()=>!!editor.bsState.vamMessage && session.canSave && !session.locked);
  const boxes=computed(()=>{
    void tick.value;
    const frame=state.frames[state.frameIndex];
    return frame ? (editor.dataManager.getFrameObject(frame.id)||[]).filter((b:any)=>b instanceof Box) : [];
  });
  const path='/tasks/'+session.taskId;
  async function retake() {
    busy.value=true;
    try { await session.retake(); } finally { busy.value=false; }
  }
  const selected=computed(()=>{
    void tick.value;
    return boxes.value.find(b=>editor.pc.selection.includes(b));
  });
  const byTrack=computed(()=>new Map(boxes.value.map(b=>[b.userData.trackId as string,b as Box])));
  const boxOf=(track:string)=>{const b=byTrack.value.get(track);return b?[b]:[]};
  const list=ref<any>(), filter=ref({...EMPTY});
  function fits(b:any) {
    const {trackId,trackName,classId}=b.userData;
    return matches(filter.value,{track:trackId,name:String(trackName||trackId),classId,data:b.userData,source:session.sourceOf(b),
      hidden:session.tools.isVeiled(trackId),locked:session.tools.locks.has(trackId)},session.definitions(b));
  }
  /** What the filter leaves, or nothing without a filter. The selected box stays, so a change does not make it vanish. */
  const listed=computed(()=>isEmpty(filter.value) ? undefined
    : new Set(boxes.value.filter(b=>b===selected.value || fits(b)).map(b=>b.userData.trackId as string)));
  watch(filter,()=>{if(selected.value && !isEmpty(filter.value) && !fits(selected.value))editor.selectObject()});
  watch(()=>listed.value && [...listed.value].join(),()=>session.tools.sift(listed.value));
  const ids=computed(()=>listed.value ? [...listed.value] : [...byTrack.value.keys()]);
  const all=(is:(id:string)=>boolean)=>(void tick.value,ids.value.length>0 && ids.value.every(is));
  const shut=()=>list.value?.closed() ?? true;
  const classesHere=computed(()=>state.classTypes.map(c=>({id:c.id,name:c.name,count:boxes.value.filter(b=>b.userData.classId===c.id).length})));
  const attributes=computed(()=>united([...new Map(boxes.value.map(b=>[b.userData.classId,b])).values()].map(b=>session.definitions(b as Box))));
  const nameOf=(b:any)=>'#'+(b.userData.trackName||b.userData.trackId);
  const colorOf=(b:any)=>state.classTypes.find(c=>c.id===b.userData.classId)?.color;
  /** The card of a box at the place of a right click in the scene, a projection or a camera */
  const menu=ref({track:'',x:0,y:0});
  /** The view under the pointer and the box there. A projection only shows the selected box. */
  function under(e:PointerEvent) {
    const target=e.target as HTMLElement;
    if (editor.actionManager.currentAction || !target.closest?.('.main-container')) return undefined;
    const view=editor.pc.renderViews.find((v:any)=>v.isEnable() && v.container?.contains(target)) as any;
    if (!view) return undefined;
    const rect=view.container.getBoundingClientRect(), at=new THREE.Vector2(e.clientX-rect.left,e.clientY-rect.top);
    if (view instanceof MainRenderView) return {view,box:view.getObjectByCanvas(at)};
    if (view instanceof Image2DRenderView) return {view,box:new SelectAction(view).getObject({offsetX:at.x,offsetY:at.y} as any)};
    if (!(view instanceof SideRenderView) || !selected.value) return undefined;
    // Its edges and corners can be taken from a little outside.
    const ray=new THREE.Raycaster(), reach=[-14,0,14];
    const near=reach.some(x=>reach.some(y=>{
      ray.setFromCamera(new THREE.Vector2(2*(at.x+x)/rect.width-1,1-2*(at.y+y)/rect.height),view.camera);
      return ray.intersectObject(selected.value as any,false).length>0;
    }));
    return {view,box:near ? selected.value : undefined};
  }
  /** A click on an empty place selects nothing, as in CVAT. A double-click there still enlarges a camera or fits a projection. */
  let empty=0;
  function clickEmpty(e:PointerEvent) {
    clearTimeout(empty);
    if (state.config.activeTranslate || e.shiftKey || e.ctrlKey) return;
    const found=under(e);
    if (!found) return;
    const main=found.view instanceof MainRenderView, tile=(e.target as HTMLElement).closest('.view-2d');
    if (found.box && !tile) return;
    finishTyping();
    const choose=()=>editor.selectObject(found.box instanceof Box ? found.box : undefined);
    if (main) choose();
    else empty=window.setTimeout(choose,300);
  }
  const cancelEmpty=()=>clearTimeout(empty);
  function openMenu(e:PointerEvent) {
    const side=(e.target as HTMLElement).closest?.('.side-view');
    const box=side && !editor.actionManager.currentAction ? selected.value : under(e)?.box;
    if (!(box instanceof Box)) return;
    editor.selectObject(box);
    menu.value={track:box.userData.trackId as string,x:e.clientX,y:e.clientY};
  }
  function changeClass(box:Box,id:string) {
    const c=state.classTypes.find(t=>t.id===id);
    if (!c || session.tools.locks.has(box.userData.trackId) || !session.canSave || editor.bsState.saving) return;
    editor.trackManager.setDataByTrackId([box.userData.trackId],{
      userData:{classId:c.id,classType:c.name,attrs:{}}
    });
    update();
  }
  const noteOf=(track:string)=>{const b=byTrack.value.get(track);return b?flags(b):''};
  function zoom(e:MouseEvent) {
    if(selected.value && (e.target as HTMLElement).closest('.instance-track-item .ant-collapse-header'))session.tools.zoomTo(selected.value as Box);
  }
  /** A reviewer who clicks an object writes the next issue about it. */
  function anchor() {
    if (reviewing.value) setTimeout(()=>{
      const label_id=session.labels.find(l=>l.track===selected.value?.userData.trackId)?.id;
      if (label_id) window.dispatchEvent(new CustomEvent('vam-anchor',{detail:{frame:number.value,label_id}}));
    });
  }
  async function jump(issue:any) {
    const idx=state.frames.findIndex(f=>session.numberOf(f)===issue.anchor.frame);
    if(idx<0)return;
    if(idx!==state.frameIndex)await editor.loadFrame(idx);
    // The frame could not be loaded, and the editor stays where it was.
    if(idx!==state.frameIndex)return;
    const track=session.labels.find(l=>l.id===issue.anchor.label_id)?.track;
    if(track)editor.selectByTrackId(track);
    if(issue.anchor.position)session.tools.lookAt(issue.anchor.position);
  }
  function nameOfLabel(id:string){void tick.value;return session.nameOf(id)}
  async function answer(issue:any) {
    busy.value=true;
    try {
      const result=await reply.send(session,issue,texts.value[issue.issue_id]);
      if(result) {Object.assign(issue,result);window.dispatchEvent(new CustomEvent('vam-refresh'))}
    } catch(e) {tell(vamMessage(e))}
    finally {busy.value=false;retry.value=reply.pending?issue.issue_id:0}
  }
  async function submit(){
    if (busy.value || (!pending.value && !session.canSave)) return;
    busy.value=true;
    try {
      if (!pending.value) {
        if (!await session.save()) return;
        await requireReviewers(session.taskId);
        const [data,feedback]=await Promise.all([vam('GET',path+'/annotations?interpolated=true'),vam('GET',path+'/issues')]);
        if(feedback.issues.some((i:any)=>i.state==='open'))throw new Error('Answer the issues before you submit.');
        const qc=await askBeforeSubmit(session.taskId,session.task.kind,session.taskRev);
        if(!qc.go)return;
        const blank=session.task.frames.map((f:any)=>f.frame).filter((n:number)=>!data.labels.some((l:any)=>atFrame(l,n)));
        if(!session.canSave || data.task_rev!==session.taskRev || state.frames.some(f=>f.needSave))throw new Error('Something has changed. Check it before you submit.');
        if(!confirm((blank.length?'Empty frames: '+blank.join(', ')+'. ':'')+'Submit and go to the next task?'))return;
        pending.value={task_rev:session.taskRev,lease_id:session.lease.leaseId,client_op:Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-'),...(qc.reason?{reason:qc.reason}:{})};
        session.readOnly('Submitting');
      }
      await vam('POST',path+'/submit',pending.value);
      pending.value=undefined;
      await session.close();
      session.readOnly('Submitted');
      const next=(await listTasks()).find(t=>t.role==='annotator' && myTurn(t) && tools[t.kind] && !viewOnly.includes(t.kind) && String(t.task_id)!==session.taskId);
      location.assign(next?editorUrl(next):'/#/vam-tasks/mine');
    } catch(e:any){
      if(pending.value && !e.uncertain){pending.value=undefined;await session.close();session.readOnly('Reload to check the state')}
      tell(vamMessage(e));
      if(issues.value.some(i=>i.state==='open'))feedback.value=true;
    } finally{busy.value=false}
  }
  function shortcut(e:KeyboardEvent){
    if(e.isComposing || (e.target as HTMLElement)?.closest('input,textarea,select,[contenteditable=true]'))return;
    if(e.ctrlKey && e.key==='Enter' && !e.repeat)submit();
  }
  const refreshEvents = [Event.ANNOTATE_SELECT, Event.ANNOTATE_ADD, Event.ANNOTATE_REMOVE,
    Event.ANNOTATE_CHANGE, Event.ANNOTATE_LOAD, Event.ANNOTATE_TRANSFORM_CHANGE, Event.FRAME_CHANGE];
  function update(){tick.value++;window.dispatchEvent(new CustomEvent('vam-refresh'))}
  let stopMenu=()=>{};
  onMounted(async()=>{
    const stops=[onClick(2,openMenu),onClick(0,clickEmpty)];
    stopMenu=()=>{stops.forEach(stop=>stop());cancelEmpty()};
    window.addEventListener('dblclick',cancelEmpty,true);
    window.addEventListener('vam-tools-changed',update);
    editor.cmdManager.addEventListener(Event.UNDO,update);
    editor.cmdManager.addEventListener(Event.REDO,update);
    window.addEventListener('keydown',shortcut,true);
    refreshEvents.forEach(event => editor.addEventListener(event,update));
    try{
      if (reviewing.value) {feedback.value=true;return}
      const data=await vam('GET',path+'/issues');
      issues.value=data.issues.filter((i:any)=>i.state!=='closed');
      feedback.value=editable.value && issues.value.some(i=>i.state==='open');
      window.dispatchEvent(new CustomEvent('vam-issues',{detail:issues.value}));
    }catch(e){tell(vamMessage(e))}
  });
  onBeforeUnmount(()=>{
    stopMenu();
    window.removeEventListener('dblclick',cancelEmpty,true);
    window.removeEventListener('vam-tools-changed',update);
    editor.cmdManager.removeEventListener(Event.UNDO,update);
    editor.cmdManager.removeEventListener(Event.REDO,update);
    window.removeEventListener('keydown',shortcut,true);
    refreshEvents.forEach(event => editor.removeEventListener(event,update));
  });
</script>
<style src="../../../shared/editor.css"></style>
<style>
.cloud-panel .instances { flex: 1 0 260px; }
.cloud-panel .note { margin-left: 6px; color: #bec1ca; font-size: 12px; }
.cloud-panel .instance-track-item { margin-bottom: 3px; padding: 0; background: #1e1f22; }
.cloud-panel .instance-track-item .ant-collapse > .ant-collapse-item > .ant-collapse-header { height: 26px; padding: 0 0 0 26px !important; line-height: 26px; }
.cloud-panel .instance-track-item .ant-collapse .ant-collapse-extra { line-height: 26px !important; }
.cloud-panel .instance-track-item .ant-collapse-header .ant-collapse-arrow { left: 0 !important; width: 26px; height: 26px; padding: 0 !important; line-height: 26px !important; text-align: center; }
.cloud-panel .instance-track-item .track-title { font-size: 13px; }
.cloud-panel .instance-track-item .detail { padding: 4px 6px 6px; border-top: 1px solid #3a393e; }
.cloud-panel, .cloud-panel .ant-collapse { font-family: -apple-system, 'Segoe UI', Arial, sans-serif; }
.cloud-panel .instance-track-item { border-radius: 6px; }
.cloud-panel .instance-track-item.active { border-color: #57ccef; }
/* All buttons of a row on one line */
.cloud-panel .instances .extra-tool { display: flex; align-items: center; }
.cloud-panel .class-header { color: #dedee3; }
.cloud-panel .class-header.active { background: #3a393e; }
.cloud-panel .instances .instance-track-item .extra-tool .anticon { color: #dedee3; font-size: 15px; }
.cloud-panel .instances .anticon { transition: color .15s; }
.cloud-panel .instances .extra-tool button:hover .anticon { color: #57ccef; }
.cloud-panel .instances .extra-tool button:hover .anticon-delete { color: #ff8a80; }
.cloud-panel .instances :is(button, [role='button']):focus-visible { outline: 2px solid #ffce76; outline-offset: -2px; }
</style>
