<template>
  <div class="vam-dock" :data-revision="tick">
    <nav aria-label="Labeling tools" class="vam-rail" @scroll="unhint">
      <template v-for="(k,n) in rail" :key="n+k">
        <hr v-if="k==='-'"/><i v-else-if="k==='~'"></i>
        <div v-else class="slot"><button :aria-label="MENUS[k]?.name||NAMES[k]" :aria-pressed="lit===k" :aria-disabled="!MENUS[k]&&!!reason(k)"
          :aria-haspopup="MENUS[k]?'menu':undefined" :data-tool="MENUS[k]?undefined:k" :data-menu="MENUS[k]?k:undefined"
          @mouseenter="hint(k,$event)" @focus="hint(k,$event)" @blur="unhint" @mouseleave="unhint" @click="MENUS[k]?toggle(k):press(k)" @contextmenu.prevent="MENUS[k]?show(k):hasDots(k)&&options(k)">
          <svg :viewBox="frameOf(k)" aria-hidden="true"><path :d="icons[k]"/></svg><i v-if="MENUS[k]" class="mark" aria-hidden="true"></i>
        </button>
        <button v-if="hasDots(k)" class="dots" :data-options="k" :aria-label="NAMES[k]+' options'" :title="NAMES[k]+' options'" :aria-expanded="panel==='draw'&&drawing===k||isMask&&panel===k" @click="options(k)"></button></div>
      </template>
      <button class="details-toggle" :aria-pressed="mobile" aria-label="Right panel" @click="mobile=!mobile">☰</button>
      <slot name="foot"/>
    </nav>
    <Teleport v-if="steps&&editing" to="#vam-steps">
      <button v-for="k in ['undo','redo']" :key="k" :data-tool="k" :aria-label="NAMES[k]" :title="NAMES[k]+' ('+keysOf[k]+')'" :disabled="!!reason(k)" @click="run(k)"><svg viewBox="0 0 24 24" aria-hidden="true"><path :d="icons[k]"/></svg></button>
    </Teleport>
    <div v-if="tip" class="vam-hint" role="tooltip" :style="{top:top+'px',left:left+'px'}">
{{label(tip)}}</div>
    <aside v-if="panel" ref="box" class="vam-options" :style="{top:boxTop+'px',left:boxLeft+'px'}">
      <header><strong>{{panel==='draw'?'Draw '+NAMES[drawing].toLowerCase():MENUS[panel]?.title||NAMES[panel].replace('…','')}}</strong>
        <button class="dismiss" aria-label="Close" @click="panel=''">×</button></header>
      <template v-if="panel==='draw'">
        <label>Class<select v-model="state.currentClass"><option v-for="c in classes" :key="c.id" :value="c.id">{{c.name}}</option></select></label>
        <template v-if="cloud">
          <h4>How to draw</h4>
          <button class="way" data-method="AI" :aria-pressed="state.config.boxMethod!=='PLACE'" @click="method('AI')"><b>Drag around the object</b><small>The box fits itself to the points inside</small></button>
          <button class="way" data-method="PLACE" :aria-pressed="state.config.boxMethod==='PLACE'" @click="method('PLACE')"><b>Place a box</b><small>One click puts down a box to adjust by hand</small></button>
        </template>
      </template>
      <template v-if="panel==='draw'||(panel==='shapes'&&!isMask)">
        <h4 v-if="cloud">Type</h4>
        <button class="way" data-way="track" :aria-pressed="ways[way]!=='shape'" @click="choose('track')"><b>Track</b><small>Follow the object across frames</small></button>
        <button class="way" data-way="shape" :aria-pressed="ways[way]==='shape'" @click="choose('shape')"><b>Shape</b><small>Label this frame only</small></button>
        <p v-if="panel==='draw'&&keysOf[drawing]">Your choice is kept. Draw with the button or <kbd>{{caps(keysOf[drawing]).join(' + ')}}</kbd>.</p>
        <label v-if="!cloud&&(panel==='shapes'||drawing==='polygon2d')" class="check"><input type="checkbox" data-set="snapToPoint" v-model="state.config.snapToPoint">Snap to points of other objects</label>
        <label v-if="!cloud&&panel==='draw'&&drawing==='box2d'">Object<select :value="session.attachTrack" @change="tools.resume($event.target.value)"><option value="">New object</option><option v-for="o in missing" :key="o.id" :value="o.id">{{o.name}} · {{o.className}}</option></select></label>
      </template>
      <template v-if="menu.length">
        <p v-if="blocked">{{blocked}}</p>
        <button v-for="k in menu" :key="k" class="line" :data-tool="k" :aria-pressed="active(k)" :aria-disabled="!!reason(k)" :title="reason(k)||USES[k]" @click="press(k)">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="icons[k]"/></svg><span>{{NAMES[k]}}</span>
          <span class="caps"><kbd v-for="c in caps(keysOf[k])" :key="c">{{c}}</kbd></span>
        </button>
      </template>
      <template v-if="panel==='view'">
        <slot name="display"/>
      </template>
      <template v-if="panel==='merge'">
        <p v-if="!others.length">There is no second object yet.</p>
        <button v-for="o in others" :key="o.id" :disabled="!!o.why" @click="merge(o)">
          {{o.title}}<small v-if="o.why">{{o.why}}</small>
        </button>
      </template>
      <template v-if="panel==='group'">
        <p v-if="!neighbours.length">There is no second object on this frame.</p>
        <button v-for="o in neighbours" :key="o.id" :aria-pressed="!!o.group&&o.group===notes.note()?.group" @click="join(o.id)">{{o.title}}{{o.group?' · Group '+o.group:''}}</button>
        <button v-if="notes.note()?.group" @click="notes.leaveGroup();done()">Leave group {{notes.note().group}}</button>
      </template>
      <template v-if="panel==='tag2d'">
        <p>Tags describe the whole frame.</p>
        <button v-for="t in frameTags" :key="t.type.id" class="line" :data-tag="t.type.label" :aria-pressed="!!t.object" @click="tools.addTag(t.type.id);done()">
          <i class="dot" :style="{background:t.type.color}"></i><span>{{t.type.name}}</span><small>{{t.object?'On this frame':'Add'}}</small>
        </button>
      </template>
      <template v-if="panel==='attach'">
        <button v-for="k in kinds.filter(k=>k!=='tag2d'&&keysOf[k])" :key="k" :disabled="!tools.classesOf(k).length" @click="attach(k)">{{NAMES[k]}}</button>
      </template>
      <template v-if="isMask&&PAINT.includes(panel)">
        <template v-if="panel!=='polygon'">
        <div class="pair"><button :aria-pressed="!mask.square" @click="mask.square=false">Round</button><button :aria-pressed="mask.square" @click="mask.square=true">Square</button></div>
        <label>Size · {{mask.size}} px<input type="range" min="1" max="200" v-model.number="mask.size"></label>
        <small><kbd>[</kbd> smaller, <kbd>]</kbd> larger, or <kbd>Shift</kbd> + scroll</small>
        </template>
        <template v-if="panel!=='eraser'">
          <label class="check"><input type="checkbox" data-set="cover" v-model="mask.cover">Replace other masks where they overlap</label>
          <label>Class of new masks<select v-model="mask.classKey"><option v-for="c in state.classTypes" :key="c.id" :value="c.label">{{c.name}}</option></select></label>
          <label v-if="unused.length">Continue an object<select value="" @change="resume"><option value="">Choose an object</option><option v-for="m in unused" :key="m.track" :value="m.track">{{className(m)}} · Frame {{m.frame}}</option></select></label>
        </template>
      </template>
    </aside>
    <VamHelp v-if="helping" :kind="kind" @close="helping=false"/>
  </div>
</template>
<script setup lang="ts">
import {computed,reactive,ref,onMounted,onBeforeUnmount,watch,nextTick} from 'vue';
import {IMAGE_KINDS} from './shapes';
import {NAMES,KEYS,USES,EditorKind,caps,onControl,toolOf} from './commands';
import {icons,frameOf} from './icons';
import {LOCKED} from './locks';
import VamHelp from './VamHelp.vue';
const props=defineProps<{editor:any;mask?:any;cloud?:boolean;onTool?:(name:string)=>void}>();
const editor=props.editor, state=editor.state, cloud=!!props.cloud;
const session=editor.vam, tools=session.tools;
const isMask=session.task.kind==='mask2d';
const tick=ref(0), mode=ref(''), panel=ref(''), drawing=ref(''), helping=ref(false), mobile=ref(false);
const left=ref(0),top=ref(0),tip=ref(''),box=ref<HTMLElement>(),boxTop=ref(0),boxLeft=ref(0);
const kind:EditorKind=cloud?'box3d':isMask?'mask2d':'box2d', keysOf=KEYS[kind];
const kinds=Object.keys(IMAGE_KINDS);
type Menu={name:string;title:string;keys:string[]};
const MENUS:Record<string,Menu>={
  shapes:{name:'More',title:'More shapes',keys:isMask?['maskCut','rect','finish']:['polyline2d','points2d','ellipse2d']},
  edit:{name:'Edit',title:'Edit the shape',keys:isMask?['slice','front','back']:['hole','fillHoles','cut','cutFirst','join','slice','simplify','front','back','attach']},
  view:{name:'View',title:'View and display',keys:['pan','zoom','hide','only','lock']},
};

const editing=computed(()=>cloud?!!editor.bsState.vamMessage && session.canSave:session.state.editing);
const rail=computed(()=>{
  if(cloud)return ['select',...(editing.value?['create','translate','-','merge','split','group']:[]),'-','fit','~'];
  if(!editing.value)return ['select','-','fit','~','view'];
  const draw=isMask?['brush','eraser','polygon','shapes','add']:['box2d','polygon2d','shapes','tag2d'];
  return ['select',...draw,'-','merge',...(isMask?[]:['split']),'group','edit','-','fit','~','view'];
});
/** Track or Shape, remembered for each shape. The less common shapes share one choice. */
const SAVED='vam-draw';
let saved:any={};try{saved=JSON.parse(localStorage.getItem(SAVED)||'{}')}catch{/* the defaults are fine */}
const ways=reactive<Record<string,string>>({...(cloud?{create:'track'}:isMask?{}:{box2d:'track',polygon2d:'track',shapes:'track'}),...saved[kind]});
if(cloud&&saved.method==='PLACE')state.config.boxMethod='PLACE';
/** What paints a mask has choices of its own: size, shape and class. */
const PAINT=['brush','eraser','polygon'];
const hasDots=(k:string)=>!MENUS[k]&&(!!ways[k]||isMask&&PAINT.includes(k));
const className=(m:any)=>state.classTypes.find((c:any)=>c.label===m.classKey)?.name||m.classKey;
const way=computed(()=>panel.value==='draw'?drawing.value:'shapes');
function remember(){try{saved=JSON.parse(localStorage.getItem(SAVED)||'{}')}catch{saved={}}localStorage.setItem(SAVED,JSON.stringify({...saved,[kind]:{...ways},...(cloud?{method:state.config.boxMethod}:{})}))}
function choose(value:string){ways[way.value]=value;remember();if(panel.value==='draw')arm()}
function method(value:string){state.config.boxMethod=value;remember();arm()}
/** Starts the shape again with the new choice and keeps the window open. */
function arm(){const k=drawing.value;if(cloud&&editor.actionManager.currentAction)editor.actionManager.stopCurrentAction();run(k);show('draw',k)}
const menu=computed(()=>MENUS[panel.value]?.keys||[]);
const blocked=computed(()=>{void tick.value;return panel.value==='edit'?reason('delete'):''});
const classes=computed(()=>cloud?state.classTypes:tools.classesOf(drawing.value||undefined));
function current(){void tick.value;return (cloud?editor.pc.selection:editor.selection)[0]?.userData}
function active(k:string){
  void tick.value;
  if(MENUS[k])return panel.value===k||(k==='shapes'&&MENUS.shapes.keys.some(active));
  if(k==='only')return hidden.value;
  if(k==='hide')return owner.value.isVeiled(chosenId());
  if(k==='lock')return owner.value.locks.has(chosenId());
  if(cloud&&k==='project')return state.config.renderProjectBox;
  if(k==='keyframe')return !!current()&&!current().computed;
  if(k==='occluded'||k==='outside')return !!current()?.[k];
  if(cloud&&k==='translate')return state.config.activeTranslate;
  if(k===panel.value)return true;
  if(mode.value)return mode.value===k;
  if(isMask)return editing.value?(k==='maskCut'?'cut':k)===props.mask?.tool:k==='select';
  if(cloud)return k===(editor.actionManager.currentAction?.name==='createObjectWith3'?'create':'select');
  return k==='select'?!state.activeTool:(IMAGE_KINDS as any)[k]?.shape===state.activeTool && !!state.activeTool;
}
/** The one button of the rail that is lit: an open window goes before the tool in use. */
const lit=computed(()=>{
  void tick.value;
  const place=(k:string)=>rail.value.includes(k)?k:Object.keys(MENUS).find(m=>rail.value.includes(m)&&MENUS[m].keys.includes(k))||'';
  if(panel.value&&panel.value!=='draw')return MENUS[panel.value]?panel.value:place(panel.value);
  if(cloud)return state.status!==undefined&&editor.actionManager.currentAction?.name==='createObjectWith3'?'create':state.config.activeTranslate?'translate':'select';
  if(mode.value)return place(mode.value);
  return rail.value.find(k=>!MENUS[k]&&active(k))||(MENUS.shapes.keys.some(active)?'shapes':'');
});
/** Leaves the tool in use, so that only one works at a time. Tells if there was one. */
function rest(){
  if(!cloud)return false;
  const busy=!!editor.actionManager.currentAction||state.config.activeTranslate;
  if(editor.actionManager.currentAction)editor.actionManager.stopCurrentAction();
  if(state.config.activeTranslate){state.config.activeTranslate=false;editor.toggleTranslate(false);editor.pc.render()}
  return busy;
}
function reason(k:string){
  void tick.value;
  if((k==='hide'||k==='lock')&&!chosenId())return isMask?'Select a mask':'Select an object';
  if(['select','help','project','fit',...MENUS.view.keys].includes(k))return '';
  if(!editing.value)return 'View only';
  if(k==='lock')return '';
  if(editor.bsState.saving||editor.bsState.doing?.saving)return 'Saving';
  const m=props.mask;
  if(isMask && (!m||m.frozen))return 'The masks are being updated';
  if(isMask){
    if(['delete','merge','slice','front','back','group'].includes(k)&&m.locks.has(m.active?.track))return LOCKED;
    if(['delete','merge','slice','front','back','group'].includes(k)&&!m.active)return 'Select a mask';
    if(k==='merge'&&m.items.length<2)return 'You need two masks on this frame';
    if(k==='finish'&&m.points.length<3)return 'Set at least three points';
    if(k==='undo'&&!m.steps.undo&&!m.points.length)return 'Nothing to undo';
    if(k==='redo'&&!m.steps.redo)return 'Nothing to redo';
    return '';
  }
  if(!cloud&&k==='undo'&&editor.cmdManager.index<0)return 'Nothing to undo';
  if(!cloud&&k==='redo'&&editor.cmdManager.index>=editor.cmdManager.cmds.length-1)return 'Nothing to redo';
  if(k==='tag2d'&&!tools.classesOf(k).length)return 'This project has no frame tags yet. A manager adds them on the Create page';
  if(kinds.includes(k)&&!tools.classesOf(k).length)return 'No class in this project uses this shape';
  if(['front','back','group'].includes(k)){
    if(!cloud&&!isMask&&current()&&tools.note()?.z===undefined)return k==='group'?'A frame tag has no group':'A frame tag has no order';
    return tools.problem('delete');
  }
  if(cloud&&k==='create'&&state.config.showSingleImgView)return 'Close the large image first';
  if(['rotateLeft','rotateRight'].includes(k)&&!current())return 'Select a box';
  if(['delete','hole','fillHoles','cut','cutFirst','join','slice','simplify','merge','split','occluded','outside','keyframe','attach'].includes(k))return tools.problem(k==='cutFirst'?'cut':k);
  return '';
}
const others=computed(()=>{
  void tick.value;
  if(isMask)return props.mask.items.map((m:any,n:number)=>({m,title:'#'+(n+1)+' '+className(m),id:m.id,why:props.mask.locks.has(m.track)?LOCKED:''})).filter((o:any)=>o.m!==props.mask.active);
  return tools.tracks().filter((t:any)=>t.kinds.some((k:string)=>k!=='tag2d')).map((t:any)=>({...t,title:'#'+t.name+' · '+t.className+(t.single?' · Shape':'')+' · '+t.frames.join(', '),why:tools.problem('merge',t.id)})).filter((o:any)=>o.id!==current()?.trackId);
});
/** Attributes, order and groups work the same for masks and for shapes. */
const notes=isMask?new Proxy({} as any,{get:(_,k)=>props.mask.notes[k]}):tools;
const neighbours=computed(()=>{void tick.value;return panel.value==='group'?notes.neighbours():[]});
const frameTags=computed<any[]>(()=>{void tick.value;return panel.value==='tag2d'?tools.frameTags():[]});
const missing=computed(()=>{void tick.value;return !cloud&&!isMask&&panel.value==='draw'?tools.missing():[]});
/** Masks of other frames that this frame does not have yet, one for each object */
const unused=computed(()=>{
  void tick.value;
  if(!isMask||!['brush','polygon'].includes(panel.value))return [];
  const used=new Set(props.mask.items.map((m:any)=>m.track));
  return session.masks.list.filter((m:any)=>!used.has(m.track)&&used.add(m.track));
});
function resume(e:any){if(e.target.value)window.dispatchEvent(new CustomEvent('vam-mask-link',{detail:e.target.value}));e.target.value='';done()}
function join(id:string){notes.toggleGroup(id);refresh();window.dispatchEvent(new Event('vam-tools-changed'))}
const label=(k:string)=>(MENUS[k]?.title||NAMES[k]).replace('…','')+(keysOf[k]?' ('+caps(keysOf[k]).join('+')+')':'');
/** Resting on a tool for half a second shows its name and key. */
let wait=0;
function hint(k:string,e:Event){
  const b=(e.currentTarget as HTMLElement).getBoundingClientRect();
  unhint();if(panel.value)return;
  wait=window.setTimeout(()=>{top.value=Math.min(innerHeight-40,Math.max(6,b.top+2));left.value=b.right+8;tip.value=k},500);
}
function unhint(){clearTimeout(wait);tip.value=''}
/** Opens a window next to the button it belongs to, inside the screen. */
async function show(name:string,from=name){
  unhint();panel.value=name;
  await nextTick();
  const owner=document.querySelector(`.vam-rail [data-menu="${from}"],.vam-rail [data-tool="${from}"]`)
    ||document.querySelector(`.vam-rail [data-menu="${Object.keys(MENUS).find(m=>MENUS[m].keys.includes(from))}"]`);
  const b=(owner||document.querySelector('.vam-rail')!).getBoundingClientRect();
  boxLeft.value=b.right+8;
  const place=()=>{boxTop.value=Math.max(8,Math.min(b.top,innerHeight-(box.value?.offsetHeight||0)-8))};
  place();requestAnimationFrame(place);
}
function toggle(k:string){if(panel.value===k)panel.value='';else show(k)}
const drawn=(k:string)=>k==='create'||k!=='tag2d'&&kinds.includes(k);
function press(k:string){run(k)}
/** The dots below a shape, or a right click on it, opens its choices. The shape itself draws at once with the last choice. */
function options(k:string){
  if(isMask){if(panel.value===k)panel.value='';else{run(k);if(props.mask.tool===k)show(k)}return}
  if(panel.value==='draw'&&drawing.value===k){panel.value='';return}
  drawing.value=k;
  if(!classes.value.some((c:any)=>c.id===state.currentClass))state.currentClass=classes.value[0]?.id||'';
  show('draw',k);
}
function refresh(){tick.value++;if(!cloud)focus()}
/** What hides one object: the masks keep that themselves. */
const owner=computed(()=>isMask?props.mask:tools);
function chosenId(){return isMask?props.mask?.active?.track:current()?.trackId}
/** Shows only the selected object, or nothing when none is selected. Also a choice in the settings of the 3D editor. */
const own=ref(false);
const hidden=computed<boolean>({get:()=>cloud?state.config.focusSelected:own.value,set:v=>{if(cloud)state.config.focusSelected=v;else own.value=v}});
function focus(){
  if(cloud){editor.pc.annotate3D.userData.focus=hidden.value;editor.pc.render()}
  else if(isMask)props.mask?.focus(hidden.value);
  else tools.focus(hidden.value);
}
watch(hidden,on=>{focus();editor.showMsg('success',on?'Only the selected object is shown. Press Shift+H to go back.':'All objects are shown.')})
function done(){panel.value='';mode.value='';refresh();window.dispatchEvent(new Event('vam-tools-changed'))}
function merge(o:any){if(isMask)props.mask.join(o.m);else tools.merge(o.id);done()}
function attach(k:string){if(tools.attach(k))done()}
function action(k:string){editor.actionManager.execute(k);refresh()}
const area=()=>document.querySelector(cloud?'.layout-wrap':'.editor-wrap') as HTMLElement;
function run(k:string){
  const why=reason(k);
  if(why){editor.showMsg('warning',why);return}
  unhint();
  const m=props.mask,was=lit.value;
  if(k==='front'||k==='back'){notes.raise(k==='front'?1:-1);done();return}
  if(k==='help'){helping.value=!helping.value;panel.value='';return}
  if(k==='tag2d'){editor.mainView.disableDraw();mode.value='';toggle(k);return}
  if(['merge','attach','group'].includes(k)){rest();show(k);return}
  // The button of the tool in use goes back to Select, as in CVAT.
  if(cloud&&(k==='create'||k==='translate')){const on=lit.value===k;rest();if(on){done();return}}
  if(k==='again')k=drawing.value||'box2d';
  if(drawn(k)){drawing.value=k;session.single=(ways[k]||ways.shapes)==='shape'}
  panel.value='';mode.value='';
  if(k==='fit'){if(cloud)action('toggleViewPosZ');else if(isMask)m.fit();else editor.mainView.fitBackgroundAsRatio();return}
  if(k==='only'){hidden.value=!hidden.value;return}
  if(k==='hide'){owner.value.veil([chosenId()]);refresh();return}
  if(k==='lock'){owner.value.lock([chosenId()]);refresh();return}
  if(k==='project'){state.config.renderProjectBox=!state.config.renderProjectBox;state.config.showImgView=true;editor.pc.renderViews.forEach((v:any)=>{if(typeof v.renderBox==='boolean')v.renderBox=state.config.renderProjectBox});editor.pc.render();return}
  if(k==='select'){
    if(cloud){rest();if(was==='select')editor.selectObject()}
    else if(isMask)mode.value='select';
    else {editor.mainView.disableDraw();if(was==='select')editor.selectObject()}
    return;
  }
  if(['rect','pan','zoom','slice'].includes(k)){
    if(isMask&&k==='rect'&&!m.choose('polygon',true))return;
    if(!isMask)editor.mainView.disableDraw();
    mode.value=k;return;
  }
  if(k==='undo'||k==='redo'){
    if(isMask)m.restore(k==='redo');
    else {editor.cmdManager[k]();if(!cloud)session.markFrames()}
  } else if(isMask){
    if(k==='add')m.add();
    else if(k==='delete')m.remove();
    else if(k==='finish')m.finish();
    else {if(!m.choose(k==='maskCut'?'cut':k))return;mode.value='';refresh();return}
  } else if(kinds.includes(k))tools.draw(k);
  else if(k==='create'||k==='translate')props.onTool?.(k==='create'?'create3DBox':'translate');
  else if(k==='rotateLeft'||k==='rotateRight'){action(k==='rotateLeft'?'rotationZLeft':'rotationZRight');return}
  else if(k==='cutFirst')tools.cut(true);
  else if(k==='outside')tools.toggleOutside();
  else if(k==='occluded')tools.toggleOccluded();
  else if(k==='keyframe')tools.toggleKeyframe();
  else tools[k]();
  done();
}
function keys(e:KeyboardEvent){
  if(e.isComposing||document.querySelector('.ant-modal-confirm'))return;
  if(helping.value){
    if(['Escape','?'].includes(e.key)){e.preventDefault();helping.value=false}
    if(e.key!=='Tab')e.stopImmediatePropagation();
    return;
  }
  if((e.target as HTMLElement)?.closest('input,textarea,select,[contenteditable=true]'))return;
  // Enter presses the button that was reached with Tab. Only a polygon that is being drawn takes it first.
  if(['Enter',' '].includes(e.key)&&!e.ctrlKey&&!(isMask&&props.mask?.points.length)&&onControl(e))return;
  if(e.key==='Escape'){if(state.config.activeTranslate)rest();done();return}
  // These keys copied boxes in the original editor, and leave the page in a browser.
  if(e.altKey&&['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();e.stopImmediatePropagation();return}
  const k=toolOf(kind,e);
  if(!k||(k==='keyframe'&&!session.boxMode)||(k==='finish'&&!isMask))return;
  if(isMask&&props.mask?.points.length&&!['finish','help'].includes(k))return;
  if(k==='delete'&&!isMask&&!cloud&&editor.mainView.currentDrawTool?.doing())return;
  e.preventDefault();e.stopImmediatePropagation();
  if(!e.repeat)run(k);
}
const openHelp=()=>{helping.value=!helping.value};
function pointer(e:PointerEvent){
  if(panel.value&&!(e.target as HTMLElement)?.closest?.('.vam-dock'))panel.value='';
  if(!mode.value||cloud||e.button!==0||!(e.target instanceof HTMLCanvasElement)||!area().contains(e.target))return;
  const target=e.target, area0=target.getBoundingClientRect(),kind=mode.value;
  if(isMask&&!target.closest('.sheet'))return;
  const m=props.mask,stage=editor.mainView.stage;
  const pixel=(ev:PointerEvent)=>{
    // A cut keeps its exact place, because rounding moves it out of a gap of one pixel.
    const near=kind==='slice'?(e:number)=>e:Math.round;
    if(isMask)return [near((ev.clientX-area0.left)*target.width/area0.width),near((ev.clientY-area0.top)*target.height/area0.height)];
    stage.setPointersPositions(ev);const pt=stage.getRelativePointerPosition();return [pt.x,pt.y];
  };
  e.preventDefault();e.stopImmediatePropagation();
  const from=pixel(e);
  if(kind==='select'){
    const item=m.maskAt(from[0],from[1]);
    window.dispatchEvent(new CustomEvent('vam-mask-select',{detail:item?.track||''}));
    return;
  }
  const ghost=document.createElement('div');
  ghost.style.cssText='position:fixed;z-index:999;pointer-events:none;border:1px dashed #74ffe2;background:#25ddc82b;transform-origin:0 0';
  document.body.appendChild(ghost);
  let x=e.clientX,y=e.clientY;
  const scroll=target.closest('.stage');
  function move(v:PointerEvent){
    v.stopImmediatePropagation();
    if(kind==='pan'){
      if(isMask)scroll?.scrollBy(x-v.clientX,y-v.clientY);
      else stage.position({x:stage.x()+v.clientX-x,y:stage.y()+v.clientY-y});
      x=v.clientX;y=v.clientY;return;
    }
    const dx=v.clientX-x,dy=v.clientY-y;
    Object.assign(ghost.style,{left:(kind==='slice'?x:Math.min(v.clientX,x))+'px',top:(kind==='slice'?y:Math.min(v.clientY,y))+'px',
      width:(kind==='slice'?Math.hypot(dx,dy):Math.abs(dx))+'px',height:(kind==='slice'?1:Math.abs(dy))+'px',
      transform:kind==='slice'?'rotate('+Math.atan2(dy,dx)+'rad)':''});
  }
  async function end(v:PointerEvent){
    window.removeEventListener('pointermove',move,true);window.removeEventListener('pointerup',end,true);
    window.removeEventListener('pointercancel',end,true);ghost.remove();
    v.stopImmediatePropagation();
    if(v.type==='pointercancel'||mode.value!==kind||kind==='pan'||Math.hypot(v.clientX-x,v.clientY-y)<4)return;
    const to=pixel(v);
    if(kind==='zoom'){
      const region=(isMask?scroll:area()) as HTMLElement;
      const scale=Math.min(region.clientWidth/Math.max(1,Math.abs(v.clientX-x)),region.clientHeight/Math.max(1,Math.abs(v.clientY-y)));
      const cx=(from[0]+to[0])/2,cy=(from[1]+to[1])/2;
      if(isMask){m.scale=Math.min(32,m.scale*scale);await nextTick();region.scrollTo(cx*m.scale-region.clientWidth/2,cy*m.scale-region.clientHeight/2)}
      else {editor.mainView.zoomTo(stage.scaleX()*scale);stage.position({x:region.clientWidth/2-cx*stage.scaleX(),y:region.clientHeight/2-cy*stage.scaleY()})}
    }else if(editing.value){
      if(kind==='slice')(isMask?m:tools).slice([from,to]);
      else {m.points=[from,[to[0],from[1]],to,[from[0],to[1]]];m.finish()}
    }
    done();
  }
  window.addEventListener('pointermove',move,true);window.addEventListener('pointerup',end,true);window.addEventListener('pointercancel',end,true);
}
watch(mode,m=>{if(isMask&&props.mask)props.mask.idle=['select','zoom','slice','rect'].includes(m)});
watch(editing,()=>done());
watch(()=>state.frameIndex,()=>{mode.value='';refresh()});
watch(mobile,v=>{document.body.classList.toggle('vam-details',v);panel.value=''});
const compact=window.matchMedia('(max-width:760px)');
let previousViews:{showImgView:boolean;showSideView:boolean}|undefined;
function adapt(){
  mobile.value=false;
  panel.value='';
  if(cloud){
    const config=state.config;
    if(compact.matches){
      previousViews={showImgView:config.showImgView,showSideView:config.showSideView};
      config.showImgView=false;
      config.showSideView=false;
    }else if(previousViews)Object.assign(config,previousViews);
  }else requestAnimationFrame(()=>{
    if(isMask)props.mask?.fit();
    else if(editor.mainView?.stage && editor.mainView.backgroundWidth)editor.mainView.fitBackgroundAsRatio();
  });
}
/** Undo and redo stand in the frame bar, as in the 3D editor, which has its own. */
const steps=ref(false), STEPS=['execute','undo','redo','reset'], stepped=()=>{tick.value++};
watch(editing,async on=>{steps.value=false;await nextTick();steps.value=!cloud&&on&&!!document.querySelector('#vam-steps')},{flush:'post'});
onMounted(()=>{
  if(!cloud){nextTick(()=>{steps.value=!!document.querySelector('#vam-steps')});STEPS.forEach(e=>editor.cmdManager.on(e,stepped))}
  if(isMask)window.addEventListener('vam-mask-shortcut',done);
  compact.addEventListener('change',adapt);
  if(compact.matches)adapt()
  window.addEventListener('pointerdown',pointer,true);window.addEventListener('keydown',keys,true);
  window.addEventListener('vam-refresh',refresh);window.addEventListener('vam-help',openHelp);
});
onBeforeUnmount(()=>{
  clearTimeout(wait);
  if(!cloud)STEPS.forEach(e=>editor.cmdManager.off(e,stepped));
  compact.removeEventListener('change',adapt);
  document.body.classList.remove('vam-details');
  window.removeEventListener('vam-mask-shortcut',done);
  window.removeEventListener('pointerdown',pointer,true);window.removeEventListener('keydown',keys,true);
  window.removeEventListener('vam-refresh',refresh);window.removeEventListener('vam-help',openHelp);
});
</script>
<style>
.vam-dock{display:flex;height:100%;color:#fff;background:#2b2a2e;font:14px/1.45 -apple-system,'Segoe UI',Arial,sans-serif}
.vam-rail{width:50px;flex:none;padding:6px 7px 0;overflow:auto;scrollbar-width:none;box-sizing:border-box}
.vam-rail{display:flex;flex-direction:column}.vam-rail>i{flex:1}.vam-rail .slot{position:relative;flex:0 1 44px;min-height:36px;padding-bottom:6px;box-sizing:border-box}
.vam-rail .slot>button:first-child{height:100%}
.vam-rail .tool-bottom{position:static;flex:none;height:auto;padding-top:4px}
/* Every tool takes the same 44 px, 38 of them for the button. An icon with dots moves up, so that icon and dots together
   stay in the middle, with 3 px around the ring of the dots. The dots answer from just under the icon to the next tool. */
.vam-rail .slot svg{width:18px;height:18px}
.vam-rail .slot:has(.dots,.mark) svg{transform:translateY(-6px)}
.vam-rail .slot :is(.dots,.mark)[class]{position:absolute;top:calc(50% + 2px);bottom:2px;left:0;width:36px;height:auto;padding:0;border:0;color:#bec1ca;background:transparent}
.vam-rail .mark{pointer-events:none}
.vam-rail :is(.dots,.mark)::after{position:absolute;top:4px;left:9px;width:18px;height:3px;background:radial-gradient(circle,currentColor 1.3px,transparent 1.6px) 0 0/6px 3px;content:''}
.vam-rail .slot .dots:is(:hover,[aria-expanded=true])[class]{color:#fff;background:none!important}
.vam-rail .dots::before{position:absolute;top:0;left:5px;width:26px;height:11px;box-sizing:border-box;border:1px solid transparent;border-radius:6px;content:''}
.vam-rail .dots:is(:hover,[aria-expanded=true])::before{border-color:currentColor}
.vam-rail .slot button[aria-pressed=true]+.dots[class][class],.vam-rail .slot button[aria-pressed=true] .mark[class]{color:#10222b}
.vam-dock .vam-rail .slot:hover>button:first-child:not([aria-disabled=true],[aria-pressed=true]){background:#4a494f}
/* Blue from the moment it is pressed, also under the pointer. */
.vam-dock .vam-rail .slot>button:first-child:not([aria-disabled=true]):active{color:#10222b;background:#57ccef!important}
.vam-dock .vam-rail .slot>button:first-child{transition:none}
.vam-rail hr{flex:none;width:28px;height:1px;margin:-3.5px auto 2.5px;border:0;background:#55545b}
.vam-dock button{font:inherit;color:inherit;cursor:pointer;border:1px solid transparent;border-radius:6px;background:#1e1f22;transition:background-color .15s}
.vam-dock .vam-rail button{background:transparent}
.vam-dock .vam-rail button:not([aria-disabled=true]):hover{background:#4a494f;border-color:transparent}
.vam-dock .vam-rail .slot>button[aria-pressed=true][aria-pressed=true]{color:#10222b;background:#57ccef}
.vam-rail button{width:36px;height:36px;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:0}
.vam-dock button:hover{border-color:#57ccef}
.vam-dock button[aria-pressed=true]{color:#10222b;background:#57ccef}
.vam-dock button[aria-disabled=true],.vam-dock button:disabled{color:#808087;border-color:transparent;cursor:not-allowed}
.vam-dock button:focus-visible{outline:2px solid #ffce76;outline-offset:1px}
.vam-rail .tool-bottom .item{width:36px;height:36px;margin:0 0 8px;border-radius:6px;background:transparent;color:#fff;transition:background-color .15s}
.vam-rail .tool-bottom .item:hover{background:#4a494f}
.vam-rail .tool-bottom .iconfont{font-size:18px}
@media(prefers-reduced-motion:reduce){.vam-dock *{transition:none!important}}
.vam-dock svg{width:20px;height:20px;flex:none;fill:none;stroke:currentColor;stroke-linejoin:round;stroke-linecap:round;stroke-width:1.7}
.vam-rail .slot path{vector-effect:non-scaling-stroke}
.vam-hint{position:fixed;z-index:12000;width:max-content;max-width:250px;background:#f5f5f7;color:#1d1d1f;border-radius:6px;font-size:13px;padding:5px 10px;white-space:nowrap;pointer-events:none;box-shadow:0 4px 18px #0005}
.vam-options{position:fixed;text-align:left;z-index:12000;width:264px;max-height:calc(100vh - 16px);padding:12px 14px 14px;border:1px solid #57575c;border-radius:8px;background:#2b2a2e;box-shadow:0 12px 40px #0007;overflow:auto;overflow-wrap:anywhere;box-sizing:border-box}
.vam-options header{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px;font-size:15px}
.vam-options .dismiss{width:28px;height:28px;font-size:18px;line-height:1;background:transparent}
.vam-options label{display:block;margin:8px 0}
.vam-options label.check{display:flex;align-items:center;gap:8px;line-height:18px}.vam-options label.check input{flex:none;width:16px;height:16px;margin:0;accent-color:#57ccef}
.vam-options input:not([type=checkbox]),.vam-options select{display:block;width:100%;margin-top:4px;padding:6px 8px;border:1px solid #8e8e98;border-radius:4px;background:#1e1f22;color:#fff;font:inherit;box-sizing:border-box}
.vam-options input[type=range]{padding:0}
.vam-options header~button,.vam-options .pair button{display:block;width:100%;margin-bottom:6px;padding:7px 10px;border-color:#57575c;text-align:left}
.vam-options .pair{display:flex;gap:6px}.vam-options .pair button{text-align:center}
.vam-options header~.line{display:flex;align-items:center;gap:9px;margin-bottom:2px;padding:6px 7px;border-color:transparent;background:transparent}
.vam-options header~.line[aria-pressed=true]{background:#57ccef}
.vam-options .line>span:first-of-type{flex:1}
.vam-options .line .dot{flex:none;width:11px;height:11px;border-radius:3px}
.vam-options .caps{display:flex;gap:3px}
.vam-options button[aria-pressed=true] small{color:#10222b}
.vam-dock kbd{padding:1px 6px;border:1px solid #6b6b72;border-radius:4px;background:#3a393e;color:#e6e6ea;font:600 11px/16px 'Segoe UI',sans-serif;box-shadow:none}
.vam-options h4{margin:10px 0 5px;color:#bec1ca;font-size:13px;font-weight:400}
.vam-options .way b{display:block;font-size:15px}
.vam-options p{margin:4px 0 8px;color:#fcb17a}
.vam-options .way~p{color:#bec1ca}
.vam-options small{color:#bec1ca}
.vam-options button small{display:block}
body:has(.vam-dock) .ant-message{top:70px!important}
.image-tool-layout:has(.vam-dock) .tools-wrap{width:auto;min-height:0}
.image-tool-layout:has(.vam-dock) .main-wrap{min-width:0}
.pc-editor .pc-editor-layout .content-container:has(.vam-dock){--rail:50px;--panel:270px}
.pc-editor .pc-editor-layout .content-container:has(.vam-dock) .tool-container{width:var(--rail)}
.pc-editor .pc-editor-layout .content-container:has(.vam-dock) .main-container{left:var(--rail);right:var(--panel)}
.pc-editor .pc-editor-layout .content-container:has(.vam-dock) .operation-container{width:var(--panel)}
@media(min-width:761px){.vam-rail .details-toggle{display:none}}
.vam-rail .details-toggle{flex:none;margin-bottom:4px}
@media(max-width:1050px){
.image-tool-layout:has(.vam-dock) .operation-wrap{width:235px}
.pc-editor .pc-editor-layout .content-container:has(.vam-dock){--panel:225px}
}
@media(max-width:760px){
.vam-options{max-width:calc(100vw - 64px)}
.pc-editor .pc-editor-layout .content-container:has(.vam-dock){--rail:50px;--panel:0px}
body:not(.vam-details) .content-container:has(.vam-dock) .operation-container,body:not(.vam-details) .image-tool-layout:has(.vam-dock) .operation-wrap{display:none}
body.vam-details .image-tool-layout:has(.vam-dock) .operation-wrap,body.vam-details .pc-editor .pc-editor-layout .content-container:has(.vam-dock) .operation-container{position:absolute;right:0;top:0;bottom:0;width:min(265px,70vw);z-index:50;background:#3a393e}
body:has(.vam-dock) :is(.tool-header,.business-container){overflow:auto;white-space:nowrap;max-width:100%}
body:has(.vam-dock) .layout-wrap{min-width:0;overflow:hidden}
}
</style>
