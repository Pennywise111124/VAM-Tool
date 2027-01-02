<template>
  <aside class="vam-inspector vam-side">
    <Teleport v-if="mounted" to="#vam-feedback">
      <button v-if="reviewing || issues.length" class="vam-act" data-open="feedback" :aria-expanded="feedback" aria-controls="vam-feedback-panel"
        @click="feedback = !feedback">
        {{ reviewing ? 'Review' : 'Issues' }}<span v-if="issueCount"> ({{ issueCount }})</span>
      </button>
      <section v-show="feedback" id="vam-feedback-panel" class="vam-side vam-drop"
        :aria-label="reviewing ? 'Review' : 'Issues'">
        <button class="feedback-close" aria-label="Close" title="Close (Esc)" @click="feedback = false">×</button>
        <Review v-if="reviewing && labelsReady" :session="editor.vam" :name-of="nameOf" @jump="jump" />
        <details v-else-if="!reviewing" open>
          <summary>Issues ({{ issues.length }})</summary>
          <p v-if="notice" class="body" role="alert">{{ notice }}</p>
          <p v-else-if="!issues.length" class="body">No issues to show.</p>
          <div class="body" v-for="issue in issues" :key="issue.issue_id">
            <button class="item" @click="jump(issue)">
              #{{ issue.issue_id }} · Frame {{ issue.anchor.frame }} · {{ aboutIssue(issue.anchor, nameOf) }}
              <small v-for="(msg, n) in issue.messages" :key="n">{{ msg.body }}</small>
            </button>
            <template v-if="vam.editing && issue.state === 'open'">
              <textarea v-model.trim="texts[issue.issue_id]" :aria-label="'Answer issue ' + issue.issue_id" placeholder="Answer this issue…" :disabled="!!retry || sending"></textarea>
              <button :disabled="sending || !texts[issue.issue_id] || (!!retry && retry !== issue.issue_id)" @click="answer(issue)">
                {{ retry === issue.issue_id ? 'Send the answer again' : 'Answer' }}
              </button>
            </template>
            <small v-else-if="issue.state === 'answered'">Answered</small>
          </div>
        </details>
      </section>
    </Teleport>
    <Quality v-if="labelsReady && editor.vam" :session="editor.vam" @jump="jump" />
    <p v-if="notice && (!feedback || reviewing)" role="alert">{{ notice }}</p>
    <ResultsBar v-model:filter="filter" :classes="classesHere" :states="STATES" :attributes="attributes" :shown="rows.length" :total="objects.length"
      :hidden="all(id => box.isVeiled(id))" :locked="all(id => box.locks.has(id))" :closed="!rows.some(o => opened.has(o.key))" :editable="!!vam.editing"
      @hide="box.veil(ids)" @lock="box.lock(ids)" @collapse="collapse" />
    <section v-if="frameTags.length || tagTypes.length" class="instances frame-tags" aria-label="Frame tags">
      <h3>Frame tags ({{ frameTags.length }})</h3>
      <div v-for="obj in frameTags" :key="obj.key" class="card" :class="{on:chosen(obj)}" data-tag>
        <div class="head">
          <button class="arrow" :aria-expanded="opened.has(obj.key)" :aria-label="opened.has(obj.key) ? 'Close details' : 'Open details'" @click="toggle(obj.key)"><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6" /></svg></button>
          <button class="item" :aria-pressed="chosen(obj)" @click="pick(obj); anchor(obj.id)"><i class="dot" :style="{background:obj.type?.color}"></i><b>{{ obj.type?.name }}</b></button>
          <LockIcon v-if="vam.editing" :on="cardOf(obj).tools.locks.has(obj.key)" @click="cardOf(obj).tools.lock([obj.key])" />
          <button v-if="vam.editing" class="arrow eye" data-act="delete" title="Delete this tag" aria-label="Delete this tag" @click="erase(obj)"><svg viewBox="0 0 24 24"><path :d="icons.delete" /></svg></button>
        </div>
        <div v-if="opened.has(obj.key)" class="detail"><ObjectCard v-bind="cardOf(obj)" tag :classes="tagChoices(obj)" @changed="refresh" @class="changeClass(obj, $event)" /></div>
      </div>
    </section>
    <section class="instances" aria-label="Instances">
      <h3>Instances ({{ objects.length }})
        <span v-if="vam.editing" class="more" @keydown.esc.stop="more = false">
          <button aria-label="More" title="More" aria-haspopup="menu" :aria-expanded="more" @click="more = !more"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h.01M12 12h.01M19 12h.01" /></svg></button>
          <button v-if="more" class="all" data-act="delete-all" :disabled="!ids.length" @click="more = false; eraseAll(rows)">{{ isEmpty(filter) ? 'Remove all' : 'Remove listed' }}</button>
        </span>
      </h3>
      <div v-for="group in groups" :key="group.id" class="group">
        <div class="class-head" :class="{on: group.id === classNow}">
          <button class="arrow" :aria-expanded="!shut.has(group.id)" :aria-label="(shut.has(group.id) ? 'Open ' : 'Close ') + group.name" @click="shut.delete(group.id) || shut.add(group.id)"><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6" /></svg></button>
          <button class="item" :title="group.type ? 'Use this class for the next object' : ''" @click="chooseClass(group.type)"><i class="dot" :style="{background:group.color}"></i><b>{{ group.name }}</b><span>({{ group.items.length }})</span></button>
          <template v-if="group.items.length">
            <LockIcon v-if="vam.editing" many :on="group.items.every(o => box.locks.has(o.key))" @click="box.lock(group.items.map(o => o.key))" />
            <button class="arrow eye" :aria-pressed="group.items.every(o => box.isVeiled(o.key))" :title="group.items.every(o => box.isVeiled(o.key)) ? 'Show these objects' : 'Hide these objects'" @click="box.veil(group.items.map(o => o.key))"><svg viewBox="0 0 24 24"><path :d="icons.hide" /><path v-if="group.items.every(o => box.isVeiled(o.key))" d="M4 21L20 3" /></svg></button>
            <button v-if="vam.editing" class="arrow eye" data-act="delete-class" title="Delete these objects" aria-label="Delete these objects" @click="eraseAll(group.items)"><svg viewBox="0 0 24 24"><path :d="icons.delete" /></svg></button>
          </template>
        </div>
        <template v-if="!shut.has(group.id)">
        <div v-for="(obj,index) in group.items" :key="obj.key + '-' + index" class="card" :class="{on:chosen(obj)}"
          :data-polygon="obj.shape && kindOf(obj.shape.className) === 'polygon2d' ? '' : undefined">
          <div class="head">
            <button class="arrow" :aria-expanded="opened.has(obj.key)" :aria-label="opened.has(obj.key) ? 'Close details' : 'Open details'" @click="toggle(obj.key)"><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6" /></svg></button>
            <button class="item" :title="[obj.shape ? obj.key + ' · Double-click to zoom in' : '', obj.flags].filter(Boolean).join('\n')" :aria-label="[obj.name, obj.flags].filter(Boolean).join(', ')" :aria-pressed="chosen(obj)" @click="pick(obj); anchor(obj.id)" @dblclick="obj.shape && editor.vam!.tools.zoomTo(obj.shape)">
              <i v-if="state.config.colorByObject" class="dot" :style="{background:obj.color}"></i><b>{{ obj.name.split(' ')[0] }}</b><small v-if="obj.flags">{{ obj.flags }}</small>
            </button>
            <LockIcon v-if="vam.editing" :on="cardOf(obj).tools.locks.has(obj.key)" @click="cardOf(obj).tools.lock([obj.key])" />
            <button class="arrow eye" :aria-pressed="cardOf(obj).tools.isVeiled(obj.key)" :title="cardOf(obj).tools.isVeiled(obj.key) ? 'Show this object' : 'Hide this object'" @click="cardOf(obj).tools.veil([obj.key])"><svg viewBox="0 0 24 24"><path :d="icons.hide" /><path v-if="cardOf(obj).tools.isVeiled(obj.key)" d="M4 21L20 3" /></svg></button>
            <button v-if="vam.editing" class="arrow eye" data-act="delete" title="Delete this object" aria-label="Delete this object" @click="erase(obj)"><svg viewBox="0 0 24 24"><path :d="icons.delete" /></svg></button>
          </div>
          <div v-if="opened.has(obj.key)" class="detail"><ObjectCard v-bind="cardOf(obj)" :classes="choices(obj)" @go="go($event, obj.key)" @changed="refresh" @class="changeClass(obj, $event)" /></div>
        </div>
        </template>
      </div>
      <p v-if="!objects.length && vam.editing" class="box-empty">{{ vam.kind === 'mask2d' ? 'Paint on the image to start a mask.' : 'Choose a tool on the left to start drawing.' }}</p>
    </section>
    <ObjectMenu v-if="menuFor" :x="menu.x" :y="menu.y" :title="menuFor.name" :color="menuFor.color" :note="menuFor.flags" @close="menu.key = ''">
      <ObjectCard v-bind="cardOf(menuFor)" :classes="choices(menuFor)" eye @go="go($event, menuFor.key)" @changed="refresh" @class="changeClass(menuFor, $event)" />
    </ObjectMenu>
  </aside>
</template>
<script setup lang="ts">
  import { computed, onBeforeUnmount, onMounted, ref, nextTick, watch } from 'vue';
  import { Event } from 'image-editor';
  import { useInjectBSEditor } from '../context';
  import { vam as request, vamMessage } from '../../../../shared/vam';
  import { IMAGE_KINDS,kindOf } from '../../../../shared/shapes';
  const props=defineProps<{mask?:any}>();
  function shapeName(o:any){ return IMAGE_KINDS[kindOf(o.className)!]?.name || 'Shape' }
  function allowed(c:any){
    const kind=Object.keys(IMAGE_KINDS).find(k=>(IMAGE_KINDS as any)[k].shape===state.activeTool);
    return !kind || editor.vam!.tools.classesOf(kind as any).some(t=>t.id===c.id);
  }
  const editor = useInjectBSEditor();
  const state = editor.state;
  const vam = computed(() => editor.bsState.vam!);
  const current = computed(() => editor.getCurrentFrame());
  import { aboutIssue } from '../../../../shared/issues';
  import { Reply } from '../../../../shared/work';
  const reply = new Reply();
  const sending = ref(false);
  const retry = ref(0);
  const texts = ref<Record<number,string>>({});
  keepDraft('vam-answers-' + editor.bsState.query.vamTaskId, texts);
  async function answer(issue:any) {
    const session = editor.vam!;
    sending.value = true;
    notice.value = '';
    try {
      const updated = await reply.send(session, issue, texts.value[issue.issue_id]);
      if (updated) {
        session.state.taskRev = session.taskRev;
        Object.assign(issue, updated);
        delete texts.value[issue.issue_id];
      }
    } catch(e) { notice.value = vamMessage(e); }
    finally { sending.value = false; retry.value = reply.pending ? issue.issue_id : 0; }
  }
  import { icons } from '../../../../shared/icons';
  import ObjectCard from '../../../../shared/ObjectCard.vue';
  import { keepDraft } from '../../../../shared/draft';
  import ResultsBar from '../../../../shared/ResultsBar.vue';
  import LockIcon from '../../../../shared/LockIcon.vue';
  import { EMPTY, STATES, isEmpty, matches, sorted, sourceNote, united } from '../../../../shared/results';
  import ObjectMenu from '../../../../shared/ObjectMenu.vue';
  import { onClick } from '../../../../shared/stillClick';
  /** What the card of an object needs. Its buttons work on that object, selected or not. */
  function cardOf(obj:any) {
    const common = {editable:!!vam.value.editing, frame:current.value?.vamFrame, revision:version.value};
    if (!obj.shape) return {...common, tools:props.mask, notes:props.mask.notesOf(obj.mask), data:{trackId:obj.key}, kind:'mask2d' as const, classes:objectTypes.value, classId:classIdOf(obj)};
    return {...common, tools:editor.vam!.tools.of(obj.shape), data:obj.shape.userData, kind:'box2d' as const, classes:objectTypes.value, classId:obj.shape.userData.classId};
  }
  /** Cards stay open until their arrow is pressed. Selecting an object opens its card once. */
  const opened = ref(new Set<string>());
  function toggle(key:string) { if (!opened.value.delete(key)) opened.value.add(key); }
  /** The card of an object at the place of a right click on the image */
  const menu = ref({key:'', x:0, y:0});
  const menuFor = computed(() => menu.value.key ? objects.value.find((o:any) => o.key === menu.value.key) : undefined);
  function openMenu(e:PointerEvent) {
    if (!(e.target instanceof HTMLCanvasElement) || editor.mainView.currentDrawTool?.doing() || editor.vam?.maskInProgress) return;
    const pt = spot(e);
    const found = pt && objectAt(pt);
    if (!found) return;
    pick(found);
    menu.value = {key:found.key, x:e.clientX, y:e.clientY};
  }
  async function go(frame?:number, track?:string) {
    const index = state.frames.findIndex(f => f.vamFrame === frame);
    if (index < 0 || editor.bsState.doing.saving) return;
    await editor.switchFrame(index);
    if (track && vam.value.kind !== 'mask2d') editor.selectByTrackId(track);
    refresh();
  }
  import Review from '../../../../shared/Review.vue';
  import Quality from '../../../../shared/Quality.vue';
  // The header and panel mount while the editor is still loading annotations.
  const labelsReady = ref(!!editor.vam?.taskRev);
  /** A save can change how a label was made, which the list and its filter show. */
  function ready() { labelsReady.value = !!editor.vam?.taskRev; version.value++; }
  onMounted(() => {
    ready();
    window.addEventListener('vam-labels-loaded',ready);
  });
  onBeforeUnmount(()=>window.removeEventListener('vam-labels-loaded',ready));
  const reviewing = computed(() => {
    const t=editor.vam?.task;
    return t && t.permission.role===t.state && ['review1','review2'].includes(t.state);
  });
  const mounted = ref(false);
  const feedback = ref(!!reviewing.value);
  const closeForQuality = () => { feedback.value = false; };
  onMounted(() => window.addEventListener('vam-quality-open', closeForQuality));
  onBeforeUnmount(() => window.removeEventListener('vam-quality-open', closeForQuality));
  const issueCount = ref(0);
  function updateFeedback(e: CustomEvent) {
    issueCount.value = e.detail.length;
    if (!reviewing.value && e.detail.some((issue:any) => issue.state === 'open')) feedback.value = true;
  }
  function closeFeedback(e: KeyboardEvent) {
    if (e.key === 'Escape' && !e.isComposing) feedback.value = false;
  }
  // The window click listener runs in capture phase, before the panel receives the click.
  function outsideFeedback(e: MouseEvent) {
    if (!(e.target instanceof Element && e.target.closest('#vam-feedback'))) locate(e);
  }
  onMounted(() => {
    mounted.value = true;
    window.addEventListener('vam-issues', updateFeedback as EventListener);
    window.addEventListener('keydown', closeFeedback, true);
  });
  onBeforeUnmount(() => {
    window.removeEventListener('vam-issues', updateFeedback as EventListener);
    window.removeEventListener('keydown', closeFeedback, true);
  });
  const issues = ref<any[]>([]);
  const notice = ref('');
  const version = ref(0);
  function shortName(data:any) {
    const name = String(data.trackName || data.trackId);
    return '#' + (name.length > 10 ? '…' + name.slice(-6) : name);
  }
  function refresh() { version.value++; window.dispatchEvent(new CustomEvent('vam-refresh')); }
  // The new shape is only complete after the event.
  function created() { setTimeout(refresh); }
  const chosen = (obj:any) => {
    void version.value;
    return obj.shape ? selected.value === 1 && editor.selection[0] === obj.shape : !!props.mask?.active && props.mask.active.track === obj.key;
  };
  const selected = computed(() => {
    void version.value;
    return editor.selection.length;
  });
  /** Classes of objects. Tags have a list of their own. */
  const objectTypes = computed(() => state.classTypes.filter((e:any) => !e.tag));
  const tagTypes = computed(() => state.classTypes.filter((e:any) => e.tag && e.active));
  const isTag = (o:any) => !!o.shape && kindOf(o.shape.className) === 'tag2d';
  const objects = computed(() => everything.value.filter(o => !isTag(o)));
  const frameTags = computed(() => everything.value.filter(isTag).map(o => ({...o, type:editor.getClassType(o.shape.userData.classId)})));
  /** The tags that the frame does not have yet, and the own one */
  const tagChoices = (obj:any) => [...new Set([obj.type, ...tagTypes.value.filter(t => !frameTags.value.some(o => o.type?.id === t.id))])].filter(Boolean);
  const everything = computed<any[]>(() => {
    void version.value;
    void vam.value.taskRev;
    const frame = current.value;
    if (!frame) return [];
    if (vam.value.kind === 'mask2d') {
      return editor.vam!.masks.list.filter(m => m.frame === frame.vamFrame).map((m, index) =>
        ({key:m.track, mask:m, name:'#' + (index+1) + ' ' + (state.classTypes.find(c=>c.label === m.classKey)?.name || m.classKey), color:props.mask?.colorOf(m),
          flags:[sourceNote(m.source), m.group ? 'Group ' + m.group : '', m.changed || m.noted ? 'Not saved yet' : ''].filter(Boolean).join(' · '), id:m.rev ? m.id : ''}));
    }
    return (editor.dataManager.getFrameObject(frame.id) || []).map((shape:any) => {
      const u = editor.getUserData(shape);
      return {key:u.trackId, name:shortName(u) + ' ' + (editor.getClassType(u.classId)?.name || 'No class'),
        id:editor.vam?.labelId(shape), shape, color:editor.mainView.colorOf(u, editor.getClassType(u.classId)?.color),
        flags:[shapeName(shape), sourceNote(editor.vam?.sourceOf(shape)), shape.userData.single ? 'Shape' : '', editor.vam?.isComputed(shape) ? 'Filled in' : '', shape.userData.occluded ? 'Occluded' : '',
          shape.userData.outside ? 'Outside' : '', shape.userData.group ? 'Group ' + shape.userData.group : ''].filter(Boolean).join(' · ')};
    });
  });
  const chosenKey = computed(() => everything.value.find((o:any) => chosen(o))?.key || '');
  watch(chosenKey, async key => {
    if (!key) return;
    opened.value.add(key);
    shut.value.delete(classIdOf(everything.value.find((o:any) => o.key === key)) || '');
    await nextTick();
    document.querySelector('.vam-inspector .card.on')?.scrollIntoView({block:'nearest'});
  });
  const filter = ref({...EMPTY});
  /** What hides and locks: the masks keep that themselves */
  const box = computed<any>(() => vam.value.kind === 'mask2d' ? props.mask : editor.vam!.tools);
  const classIdOf = (obj:any) => obj.shape ? obj.shape.userData.classId : state.classTypes.find(c => c.label === obj.mask.classKey)?.id;
  const definitionsOf = (obj:any) => obj.shape ? editor.vam!.definitions(obj.shape.userData.classId) : editor.vam!.definitionsOf(obj.mask.classKey);
  function fits(obj:any) {
    // A mask is on one frame and keeps all its attributes in one place.
    const data = obj.shape ? obj.shape.userData : {single:true, fixed:obj.mask.attributes, values:obj.mask.attributes};
    return matches(filter.value, {track:obj.key, name:obj.shape ? String(data.trackName || data.trackId) : obj.name.split(' · ').pop(), classId:classIdOf(obj), data, source:obj.shape ? editor.vam!.sourceOf(obj.shape) : obj.mask.source,
      hidden:box.value.isVeiled(obj.key), locked:box.value.locks.has(obj.key)}, definitionsOf(obj));
  }
  /** The selected object stays in the list, so a change does not make it vanish. */
  const rows = computed<any[]>(() => sorted(isEmpty(filter.value) ? objects.value : objects.value.filter(o => chosen(o) || fits(o)), o => o.name, filter.value.order));
  const ids = computed<string[]>(() => rows.value.map(o => o.key));
  const all = (is:(id:string) => boolean) => (void version.value, ids.value.length > 0 && ids.value.every(is));
  /** The objects under their classes, as in the 3D editor. A search shows only the classes it finds. */
  const shut = ref(new Set<string>());
  const more = ref(false);
  const groups = computed(() => {
    const list = objectTypes.value.map((c:any) => ({id:String(c.id), type:c as any, name:c.name, color:c.color, items:rows.value.filter(o => classIdOf(o) === c.id)}));
    const rest = rows.value.filter(o => !state.classTypes.some(c => c.id === classIdOf(o)));
    if (rest.length) list.push({id:'', type:undefined, name:'No class', color:'#ffa900', items:rest});
    return isEmpty(filter.value) ? list : list.filter(e => e.items.length);
  });
  const classNow = computed(() => String(vam.value.kind === 'mask2d' ? state.classTypes.find(c => c.label === props.mask?.classKey)?.id : state.currentClass));
  function chooseClass(type?:any) {
    if (!type || !vam.value.editing || !allowed(type)) return;
    if (vam.value.kind === 'mask2d') props.mask.pickClass(type.label);
    else state.currentClass = type.id;
  }
  function eraseAll(list:any[]) {
    const keys = list.map(o => o.key);
    return vam.value.kind === 'mask2d' ? props.mask.remove(keys) : editor.vam!.tools.delete(keys);
  }
  function collapse() {
    const open = !rows.value.some(o => opened.value.has(o.key));
    if (open) shut.value.clear();
    rows.value.forEach(o => open ? opened.value.add(o.key) : opened.value.delete(o.key));
  }
  watch(filter, () => {
    if (!isEmpty(filter.value)) shut.value.clear();
    const obj = objects.value.find(o => chosen(o));
    if (!obj || isEmpty(filter.value) || fits(obj)) return;
    if (obj.shape) editor.selectObject();
    else window.dispatchEvent(new CustomEvent('vam-mask-select', {detail:''}));
  });
  const sifted = computed(() => isEmpty(filter.value) ? undefined : ids.value);
  watch(() => sifted.value?.join(), () => box.value?.sift(sifted.value && new Set(sifted.value)));
  const classesHere = computed(() => objectTypes.value.map(c => ({id:c.id, name:c.name, count:objects.value.filter(o => classIdOf(o) === c.id).length})));
  const attributes = computed(() => united([...new Map(objects.value.map(o => [classIdOf(o), o])).values()].map(definitionsOf)));
  function resetTrack() { editor.vam!.attachTrack = ''; refresh(); }
  /** Every shape of the object keeps its form, so only classes that use all of them are offered. */
  const shapesOf = computed(() => {
    void version.value;
    const same = new Set(objectTypes.value.map((c:any) => [...(c.kinds || [])].sort().join())).size < 2;
    return same ? undefined : new Map(editor.vam!.tools.tracks().map((t:any) => [t.id, t.kinds]));
  });
  function choices(obj:any) {
    const used = obj.shape && shapesOf.value?.get(obj.key);
    return used ? objectTypes.value.filter((c:any) => c.id === obj.shape.userData.classId || used.every((k:string) => c.kinds.includes(k))) : objectTypes.value;
  }
  function changeClass(obj:any, classId:string) {
    const id = obj.key;
    const c = editor.getClassType(classId);
    if (c && !obj.shape) {
      if (props.mask.setClass(obj.mask, c.label)) opened.value.add(obj.mask.track);
      return refresh();
    }
    if (!id || !c || !vam.value.editing || editor.vam!.tools.locks.has(id)) return;
    const data = {classId:c.id,classType:c.name};
    const objects = editor.trackManager.getObjects([id]);
    editor.cmdManager.withGroup(() => {
      editor.cmdManager.execute('update-track',[{trackId:id,data}]);
      editor.cmdManager.execute('update-user-data',{objects,data:{...data,attrs:{}}});
    });
    editor.vam!.markFrames();
    refresh();
  }
  function select() {
    resetTrack();
    editor.mainView.disableDraw();
    editor.selectObject();
  }
  function pick(obj:any) {
    if (!obj.shape) window.dispatchEvent(new CustomEvent('vam-mask-select', {detail:obj.key}));
    else {
      select();
      editor.selectObject(obj.shape);
    }
  }
  async function erase(obj:any) {
    if (obj.shape) return editor.vam!.tools.delete([obj.key]);
    pick(obj);
    await nextTick();
    props.mask.remove([obj.key]);
  }
  async function jump(issue:any) {
    if (editor.vam?.maskInProgress || editor.bsState.doing.saving) return;
    const { frame, camera, label_id, position } = issue.anchor;
    if (camera && camera !== editor.vam!.camera) {
      // The editor shows one camera, so the page opens again at the camera of the issue.
      if (editor.needSave() && !(await editor.vam!.save(true))) return;
      const query = new URLSearchParams({ vamTaskId: editor.vam!.taskId, camera, frame: String(frame), ...(label_id ? { label: label_id } : {}), ...(position ? { at: `${position.x},${position.y}` } : {}) });
      window.location.search = query.toString();
      return;
    }
    const index = state.frames.findIndex(f => f.vamFrame === issue.anchor.frame);
    if (index < 0) return;
    if (current.value !== state.frames[index]) {
      editor.mainView.disableDraw();
      await editor.switchFrame(index);
      // The frame could not be loaded, and the editor stays where it was.
      if (current.value !== state.frames[index]) return;
    }
    await nextTick();
    const obj = objects.value.find(o => o.id === issue.anchor.label_id);
    if (obj) pick(obj);
    if (position) (props.mask && vam.value.kind === 'mask2d' ? props.mask : editor.vam!.tools).lookAt(position.x, position.y);
  }
  function nameOf(id:string) { void version.value; return editor.vam!.nameOf(id); }
  function anchor(label_id?:string,position?:{x:number;y:number}) {
    if (!reviewing.value || !current.value || (!label_id && !position)) return;
    const detail={frame:current.value.vamFrame,camera:editor.vam!.camera,label_id,position};
    window.dispatchEvent(new CustomEvent('vam-anchor',{detail}));
  }
  /** The pixel of the image under the pointer */
  function spot(e:MouseEvent) {
    const canvas = e.target as HTMLCanvasElement;
    if (vam.value.kind === 'mask2d') {
      if (!canvas.closest('.sheet')) return undefined;
      const box = canvas.getBoundingClientRect();
      return {x:(e.clientX-box.left)*canvas.width/box.width, y:(e.clientY-box.top)*canvas.height/box.height};
    }
    if (!canvas.closest('.editor-wrap')) return undefined;
    const stage = editor.mainView.stage;
    stage.setPointersPositions(e);
    return stage.getRelativePointerPosition() || undefined;
  }
  function objectAt(pt:{x:number;y:number}) {
    if (vam.value.kind === 'mask2d') {
      const mask = props.mask?.maskAt(Math.floor(pt.x), Math.floor(pt.y));
      return mask && objects.value.find((o:any) => o.mask === mask);
    }
    const hit = editor.vam!.tools.at(pt.x, pt.y);
    return hit && objects.value.find((o:any) => o.shape === hit);
  }
  function locate(e:MouseEvent) {
    if (!reviewing.value || !(e.target instanceof HTMLCanvasElement)) return;
    const pt = spot(e);
    if (!pt) return;
    const found = objectAt(pt);
    if (found?.id) return anchor(found.id);
    const x = Math.floor(pt.x), y = Math.floor(pt.y);
    const info = current.value?.vamFile?.info;
    const image = current.value?.imageData?.image;
    if (x>=0 && y>=0 && x<(info?.width || image?.naturalWidth) && y<(info?.height || image?.naturalHeight)) anchor(undefined,{x,y});
  }
  function key(e:KeyboardEvent) {
    if ((e.target as HTMLElement)?.closest('input,textarea,select,[contenteditable=true]') || e.isComposing) return;
    if (vam.value.kind === 'box2d' && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
      e.preventDefault();
      e.stopImmediatePropagation();
      if (!vam.value.editing || editor.bsState.doing.saving) return;
      if (editor.mainView.currentDrawTool?.doing()) editor.mainView.disableDraw();
      else if (e.shiftKey) editor.cmdManager.redo();
      else editor.cmdManager.undo();
      editor.vam?.markFrames();
      refresh();
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || e.isComposing ||
        !vam.value.editing || (e.target as HTMLElement)?.closest('input,textarea,select,[contenteditable=true]')) return;
    if (e.key.toLowerCase() === 't') {
      e.preventDefault();
      e.stopImmediatePropagation();
      if (!chosenKey.value) { notice.value = 'Select an object before you change its class.'; return; }
      opened.value.add(chosenKey.value);
      nextTick(() => document.querySelector<HTMLElement>('.card.on .class-pick')?.focus());
      return;
    }
    if (/^[1-9]$/.test(e.key)) {
      e.preventDefault();
      e.stopImmediatePropagation();
      const type = objectTypes.value[Number(e.key)-1];
      if(type && !allowed(type))return;
      if (type && props.mask && vam.value.kind === 'mask2d') { props.mask.pickClass(type.label); editor.showMsg('success' as any, 'New masks: ' + type.name); }
      else if (type) state.currentClass = type.id;
    }
  }
  let stopMenu = () => {};
  onMounted(async () => {
    stopMenu = onClick(2, openMenu);
    window.addEventListener('click',outsideFeedback,true);
    editor.on(Event.FRAME_CHANGE, resetTrack);
    editor.on(Event.SELECT, refresh);
    editor.on(Event.DRAW, refresh);
    editor.on(Event.ANNOTATE_CREATE, created);
    window.addEventListener('vam-mask-update', refresh);
    window.addEventListener('vam-tools-changed',refresh);
    window.addEventListener('keydown', key, true);
    try {
      if (reviewing.value) return;
      const data = await request('GET','/tasks/' + vam.value.taskId + '/issues');
      issues.value = data.issues.filter((i:any) => i.state !== 'closed');
      window.dispatchEvent(new CustomEvent('vam-issues', {detail:issues.value}));
    } catch (e) { notice.value = vamMessage(e); }
  });
  onBeforeUnmount(() => {
    stopMenu();
    window.removeEventListener('click',outsideFeedback,true);
    editor.off(Event.FRAME_CHANGE, resetTrack);
    editor.off(Event.SELECT, refresh);
    editor.off(Event.DRAW, refresh);
    editor.off(Event.ANNOTATE_CREATE, created);
    window.removeEventListener('keydown', key, true);
    window.removeEventListener('vam-mask-update', refresh);
    window.removeEventListener('vam-tools-changed',refresh);
  });
</script>
<style src="../../../../shared/editor.css"></style>
