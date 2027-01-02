<template>
  <div class="vam-mask" v-if="visible">

    <button v-if="vam?.unconfirmed && vam?.editing" class="retry" :disabled="busy" @click="editor.save()">Save again</button>
    <span class="position">{{ note }}{{ position && ' · ' + position }}</span>
    <div class="stage" ref="stage" @wheel.prevent="zoom" @mousedown.middle.prevent @contextmenu.prevent :class="{moving:space, resting:idle || !vam?.editing}">
      <div class="sheet" :style="{ width: `${width * scale}px`, height: `${height * scale}px` }">
        <canvas ref="picture" :width="width" :height="height" :style="look"></canvas>
        <canvas
          ref="paint"
          :width="width"
          :height="height"
          :style="{ imageRendering: smooth ? 'auto' : 'pixelated' }"
          @pointerdown="onDown"
          @pointermove="onMove"
          @pointerup="onUp" @pointercancel="onUp"
          @pointerleave="over = false"
          @dblclick="finish"
        ></canvas>
        <svg :viewBox="`0 0 ${width} ${height}`">
          <template v-if="points.length">
            <polygon :points="line([...points, tip])" />
            <polyline :points="line([...points, tip])" />
            <line v-for="(p, n) in points" :key="n" :class="{ first: !n && points.length > 2 }" :x1="p[0]" :y1="p[1]" :x2="p[0]" :y2="p[1]" />
          </template>
          <template v-if="over && config.helperLine.showLine">
            <path class="guide" :d="`M0 ${tip[1]}H${width}M${tip[0]} 0V${height}`" />
          </template>
          <g v-if="dab" class="dab" :data-size="dab.size">
            <template v-for="n in 2" :key="n">
              <rect v-if="square" :x="dab.x" :y="dab.y" :width="dab.size" :height="dab.size" />
              <circle v-else :cx="dab.x + dab.size / 2" :cy="dab.y + dab.size / 2" :r="dab.size / 2" />
            </template>
          </g>
        </svg>
        <IssuePin v-for="i in spots" :key="i.issue_id" :id="i.issue_id" :x="(i.anchor.position.x + 0.5) * scale" :y="(i.anchor.position.y + 0.5) * scale" />
        <template v-if="config.showClassTitle">
          <span v-for="t in tags" :key="t.id" class="tag" :class="{ on: t.id === active?.track }" :style="{ left: `${t.x * scale}px`, top: `${t.y * scale}px`, background: t.color, color: textOn(t.color), fontSize: `${settings.textSize}px` }">{{ t.text }}</span>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
  import { computed, nextTick, onBeforeUnmount, ref, shallowRef, watch } from 'vue';
  import { Event, MsgType } from 'image-editor';
  import { useInjectBSEditor } from '../context';
  import type { IMask } from './VamMasks';
  import { Mask, crosses } from '../../../../shared/mask';
  import { onControl } from '../../../../shared/commands';
  import { LOCKED, Locks } from '../../../../shared/locks';
  import type { Notes } from '../../../../shared/attributes';
  import { objectColor, textOn } from '../../../../shared/colors';
  import { deletion } from '../../../../shared/tracks';
  import IssuePin from '../../../../shared/IssuePin.vue';
  import { spotsOn } from '../../../../shared/issues';
  import { settings, textOf } from '../../../../shared/settings';

  const TOOLS = { brush: 'Brush', eraser: 'Eraser', polygon: 'Polygon', cut: 'Polygon eraser' };
  type ITool = keyof typeof TOOLS;

  const editor = useInjectBSEditor();
  const vam = computed(() => editor.bsState.vam);
  const busy = computed(() => editor.bsState.doing.saving);
  const frozen = computed(() => busy.value || !!vam.value?.unconfirmed);
  const visible = ref(false);
  const picture = ref<HTMLCanvasElement>();
  const paint = ref<HTMLCanvasElement>();
  const width = ref(0);
  const height = ref(0);
  const stage = ref<HTMLElement>();
  const scale = ref(1);
  const tool = ref<ITool>('brush');
  const size = ref(10);
  const classKey = ref('');
  const position = ref('');
  const points = ref<number[][]>([]);
  const square = ref(false);
  /** New pixels take the place of those of other masks */
  const cover = ref(false);
  /** A tool of the column is in use that does not paint */
  const idle = ref(false);
  const over = ref(false);
  /** The pointer in pixels of the image */
  const tip = ref([0, 0]);
  const { config } = editor.state;
  const look = computed(() => ({
    filter: `brightness(${1 + config.brightness / 100}) contrast(${1 + config.contrast / 100}) saturate(${1 + settings.saturation / 100})`,
    imageRendering: (config.imageSmoothing ? 'auto' : 'pixelated') as any,
  }));
  /** A picture that is made smaller leaves out rows and columns when it is not smooth, so a small round spot looks square. */
  const smooth = computed(() => scale.value * window.devicePixelRatio < 1);
  const line = (list: number[][]) => list.map((e) => e.join(',')).join(' ');
  /** The pixels under the brush, at the place where they will be painted */
  const dab = computed(() => {
    if (!over.value || idle.value || space.value || frozen.value || !vam.value?.editing || !['brush', 'eraser'].includes(tool.value)) return undefined;
    const now = Math.max(1, Math.round(Number(size.value) || 1));
    return { size: now, x: Math.round(tip.value[0] - now / 2), y: Math.round(tip.value[1] - now / 2) };
  });
  const shown = ref<number>();
  const spots = computed(() => spotsOn(shown.value, editor.vam?.camera));
  const nameOf = (key: string) => editor.state.classTypes.find((e) => e.label === key)?.name || key;
  const colorOf = ({ classKey: key, track }: IMask) => {
    const own = config.colorByObject && [...new Set(editor.vam!.masks.list.map((e) => e.track))].indexOf(track) + 1;
    return own ? objectColor(own) : editor.state.classTypes.find((e) => e.label === key)?.color || '#b39ddb';
  };
  const tags = shallowRef<{ id: string; text: string; color: string; x: number; y: number }[]>([]);
  const note = computed(() => {
    if (points.value.length > 2) return 'Click the first point or press Enter to finish';
    if (active.value) return `#${items.value.indexOf(active.value) + 1} ${nameOf(active.value.classKey)}`;
    return vam.value?.editing && !idle.value ? `New ${nameOf(classKey.value)}` : 'No mask selected';
  });
  const items = shallowRef<IMask[]>([]);
  const active = shallowRef<IMask>();
  /** What undo and redo can do now. The steps are kept with the masks. */
  const steps = shallowRef({ undo: false, redo: false });
  let last: number[] | undefined;
  let frame: any;

  async function show() {
    if (vam.value?.kind !== 'mask2d') return;
    frame = editor.getCurrentFrame();
    const image = frame?.imageData?.image;
    if (!image) return;
    shown.value = frame.vamFrame;
    const [w, h] = [image.naturalWidth || image.width, image.naturalHeight || image.height];
    const same = visible.value && w === width.value && h === height.value;
    [width.value, height.value] = [w, h];
    classKey.value = classKey.value || editor.state.classTypes[0]?.label || '';
    points.value = [];
    // What could not be saved can still be undone.
    if (!editor.vam!.masks.frames.size) editor.vam!.masks.clearHistory();
    visible.value = true;
    await nextTick();
    if (!same || !settings.keepZoom) fit();
    picture.value?.getContext('2d')?.drawImage(image, 0, 0);
    refresh();
    active.value = items.value.find(m => m.id === editor.bsState.query.label) || items.value[0];
  }
  function refresh() {
    items.value = editor.vam!.masks.list.filter((e) => e.frame === frame.vamFrame);
    if (active.value && !items.value.includes(active.value)) active.value = undefined;
    tags.value = items.value.flatMap((e, n) => {
      const first = unseen(e) ? -1 : e.mask.pixels.indexOf(1);
      if (first < 0) return [];
      const text = textOf({ id: n + 1, name: nameOf(e.classKey), note: { definitions: editor.vam!.definitionsOf(e.classKey), fixed: e.attributes || {}, values: e.attributes || {} } });
      if (!text) return [];
      return [{ id: e.track, text, color: colorOf(e), x: first % width.value, y: Math.floor(first / width.value) }];
    });
    steps.value = { undo: editor.vam!.masks.canUndo, redo: editor.vam!.masks.canRedo };
    draw();
    window.dispatchEvent(new window.Event('vam-mask-update'));
  }
  /** Paints the masks, or only the part of the picture that a stroke changed. The selected mask is stronger and has an edge. */
  function draw(part = [0, 0, width.value, height.value]) {
    const context = paint.value?.getContext('2d');
    if (!context) return;
    const wide = width.value;
    const [left, top] = part.map((e) => Math.max(0, Math.floor(e)));
    const [right, bottom] = [Math.min(wide, Math.ceil(part[2])), Math.min(height.value, Math.ceil(part[3]))];
    if (right <= left || bottom <= top) return;
    const chosen = active.value;
    const faint = Math.round(255 * (config.maskOpacity ?? 0.45));
    const strong = Math.min(255, faint + 50);
    const data = context.createImageData(right - left, bottom - top);
    const colors = new Uint32Array(data.data.buffer);
    // Larger numbers are painted last, so they lie in front.
    items.value.filter((e) => !unseen(e) && (!focused || e === chosen)).sort((a, b) => a.z - b.z).forEach((item) => {
      const color = colorOf(item);
      const [r, g, b] = [1, 3, 5].map((e) => parseInt(color.slice(e, e + 2), 16));
      const paintOf = (alpha: number) => ((alpha << 24) | (b << 16) | (g << 8) | r) >>> 0;
      const own = item === chosen;
      const [inside, edge] = [paintOf(own ? strong : faint), 0xffffffff];
      const { pixels } = item.mask;
      for (let y = top, at = 0; y < bottom; y++) {
        for (let x = left, i = y * wide + left; x < right; x++, i++, at++) {
          if (!pixels[i]) continue;
          const rim = own && (x === 0 || x === wide - 1 || !pixels[i - 1] || !pixels[i + 1] || !pixels[i - wide] || !pixels[i + wide]);
          colors[at] = rim ? edge : inside;
        }
      }
    });
    context.putImageData(data, left, top);
  }
  let focused = false;
  /** Objects a person hid one by one, on all frames */
  const closed = new Set<string>();
  const isVeiled = (track = '') => closed.has(track);
  function veil(ids: string[], hide = !ids.every(isVeiled)) {
    ids.forEach((e) => (hide ? closed.add(e) : closed.delete(e)));
    refresh();
  }
  const locks = new Locks();
  function lock(ids: string[], on?: boolean) {
    locks.set(ids, on);
    refresh();
  }
  /** True, with a message, when the mask must stay as it is */
  function kept(item?: IMask) {
    const stop = !!item && locks.has(item.track);
    if (stop) editor.showMsg(MsgType.warning, LOCKED);
    return stop;
  }
  let listed: Set<string> | undefined;
  /** Only these masks are on screen while the results are filtered */
  function sift(tracks?: Set<string>) {
    listed = tracks;
    draw();
  }
  const unseen = (item: IMask) => closed.has(item.track) || (!!listed && !listed.has(item.track));
  /** Shows only the active mask */
  function focus(on = focused) {
    focused = on;
    draw();
  }
  watch([active, () => config.maskOpacity], () => draw());
  watch(() => [config.colorByObject, settings.text], () => visible.value && refresh());
  function changed(item: IMask) {
    item.changed = true;
    frame.needSave = true;
    refresh();
  }
  /** For steps that touch other masks or frames than the active one */
  function rebuilt(item?: IMask) {
    active.value = item;
    editor.vam!.markFrames();
    refresh();
    active.value = item && items.value.includes(item) ? item : items.value[0];
  }
  function restore(redo = false) {
    if (!vam.value?.editing || frozen.value || last) return;
    if (!redo && points.value.length) { points.value = points.value.slice(0,-1); return; }
    // Redo may select another mask, which would get the polygon.
    if (drawing()) return;
    const { masks } = editor.vam!;
    if (redo ? masks.canRedo : masks.canUndo) rebuilt(masks.restore(redo) || active.value);
  }
  function attempt(change: () => IMask | undefined) {
    if (!vam.value?.editing || frozen.value || last || points.value.length) return;
    try {
      rebuilt(change());
    } catch (e: any) {
      editor.showMsg(MsgType.warning, e.message);
    }
  }
  /** Joins another mask of this frame into the active one. */
  function join(other: IMask) {
    const item = active.value as IMask;
    if (kept(item) || kept(other)) return;
    if (item) attempt(() => (editor.vam!.masks.join(item, other), item));
  }
  /** Cuts the active mask along a line in pixels of the image. */
  function slice(line: number[][]) {
    const item = active.value as IMask;
    if (kept(item)) return;
    if (item) attempt(() => (editor.vam!.masks.slice(item, line), item));
  }
  /** The front mask at a pixel */
  function maskAt(x: number, y: number) {
    return [...items.value].reverse().sort((a, b) => b.z - a.z).find((e) => !unseen(e) && e.mask.pixels[y * width.value + x]);
  }
  function describe(change: (item: IMask) => boolean, item = active.value as IMask) {
    if (!item || !vam.value?.editing || frozen.value || last || points.value.length || kept(item) || !change(item)) return false;
    rebuilt(item);
    return true;
  }
  function regrouped(item: IMask, other?: string) {
    const { masks } = editor.vam!;
    if ([...masks.groupChange(item, other).keys()].some((e) => locks.has(e))) {
      editor.showMsg(MsgType.warning, LOCKED);
      return false;
    }
    return masks.setGroup(item, other);
  }
  /** Attributes, order and group of one mask, or of the active one */
  const notesOf = (own?: IMask): Notes => ({
    note() {
      const item = own || active.value;
      if (!item) return undefined;
      const { attributes, z, group, classKey: key } = item;
      return { definitions: editor.vam!.definitionsOf(key), fixed: attributes, values: attributes, z, group };
    },
    setAttribute: (definition, value) => describe((e) => editor.vam!.masks.setAttribute(e, definition, value), own),
    setOrder: (z) => describe((e) => editor.vam!.masks.setOrder(e, z), own),
    raise(direction) {
      const done = describe((e) => editor.vam!.masks.raise(e, direction), own);
      if (!done) editor.showMsg(MsgType.warning, direction > 0 ? 'The mask is already on top' : 'The mask is already at the bottom');
      return done;
    },
    neighbours: () =>
      items.value
        .map((e, n) => ({ id: e.track, title: `Mask ${n + 1}`, group: e.group }))
        .filter((e) => e.id !== (own || active.value)?.track),
    toggleGroup: (id) => describe((e) => regrouped(e, id), own),
    leaveGroup: () => describe((e) => regrouped(e), own),
  });
  const notes = notesOf();
  /** The class of the next mask, and of the new one that is still empty */
  function pickClass(key: string) {
    classKey.value = key;
    const item = active.value as IMask;
    if (item && !item.rev && item.mask.empty) setClass(item, key);
  }
  function setClass(item: IMask, key: string) {
    return describe((e) => editor.vam!.masks.setClass(e, key), item);
  }
  /** For the tool column, which has no state of its own */
  defineExpose({
    join, slice, lookAt, focus, veil, isVeiled, locks, lock, sift, notesOf, restore, choose, add: () => drawing() || add(), remove, fit, finish, setClass, pickClass, colorOf,
    tool, size, square, cover, idle, points, classKey, items, active, steps, frozen, scale, notes, maskAt,
  });
  function pickMask(e:any) {
    const item = items.value.find(m => m.track === e.detail);
    if (item || !e.detail) select(item);
  }
  function shortcuts(e: KeyboardEvent) {
    if (!visible.value || e.altKey || e.isComposing || (e.target as HTMLElement)?.closest('input,textarea,select,[contenteditable=true]')) return;
    if(e.code==='Space' && !e.ctrlKey && !e.metaKey) {
      if (onControl(e)) return;
      e.preventDefault(); e.stopImmediatePropagation(); space.value=true; return;
    }
    const key = e.key.toLowerCase();
    const mod = e.ctrlKey || e.metaKey;
    if (!(mod ? ['s','z'].includes(key) : ['p','e','[',']'].includes(key))) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    if (!vam.value?.editing || busy.value || last || e.repeat && mod) return;
    if (frozen.value && key !== 's') return;
    if (key === 's') {
      if (points.value.length) return editor.showMsg(MsgType.warning, 'Finish the polygon before you save');
      editor.save();
    } else if (key === 'z') restore(e.shiftKey);
    else if (key === 'p' || key === 'e') {
      window.dispatchEvent(new window.Event('vam-mask-shortcut'));
      choose(key === 'p' ? 'brush' : 'eraser');
    }
    else size.value = Math.min(200,Math.max(1,Number(size.value)+(key === '[' ? -1 : 1)));
  }
  window.addEventListener('keydown', shortcuts, true);
  window.addEventListener('vam-mask-select', pickMask);
  onBeforeUnmount(() => {
    window.removeEventListener('keydown', shortcuts, true);
    window.removeEventListener('vam-mask-select', pickMask);
  });
  /** True, with a message, when a polygon is half done, because another tool or mask would lose its points. */
  function drawing() {
    const half = !!points.value.length;
    if (half) editor.showMsg(MsgType.warning, 'Finish the polygon with Enter, or take its points back with Ctrl+Z');
    return half;
  }
  function choose(key: ITool, fresh = false) {
    if ((fresh || key !== tool.value) && drawing()) return false;
    tool.value = key;
    return true;
  }
  function select(item?: IMask) {
    if (item !== active.value && !drawing()) active.value = item;
  }
  function add() {
    if (!classKey.value) return;
    editor.vam!.masks.remember();
    active.value = editor.vam!.masks.add(frame.vamFrame, classKey.value, width.value, height.value);
    changed(active.value);
  }
  /** Deletes the selected mask, or those of the given objects on this frame. Asks first. */
  async function remove(tracks?: string[]) {
    if (drawing()) return;
    const wanted = tracks ? items.value.filter((e) => tracks.includes(e.track)) : [active.value as IMask].filter(Boolean);
    const free = wanted.filter((e) => !locks.has(e.track));
    if (!free.length) return void kept(wanted[0]);
    const about = free.map((e) => ({ name: `${items.value.indexOf(e) + 1}`, className: nameOf(e.classKey), frames: 1, single: true }));
    const sure = await editor.showConfirm(deletion(about)).then(() => true, () => false);
    const gone = free.filter((e) => items.value.includes(e));
    if (!sure || frozen.value || !gone.length) return;
    editor.vam!.masks.remember();
    gone.forEach((e) => editor.vam!.masks.remove(e));
    frame.needSave = true;
    refresh();
    active.value = items.value.find(m => m.id === editor.bsState.query.label) || items.value[0];
  }

  function at(event: PointerEvent) {
    const box = (paint.value as HTMLCanvasElement).getBoundingClientRect();
    return [
      ((event.clientX - box.left) * width.value) / box.width,
      ((event.clientY - box.top) * height.value) / box.height,
    ];
  }
  const space = ref(false);
  let pan: number[] | undefined;
  /** Moves a pixel of the image to the middle */
  function lookAt(x: number, y: number) {
    const el = stage.value;
    const box = paint.value?.getBoundingClientRect();
    if (!el || !box) return;
    const view = el.getBoundingClientRect();
    el.scrollBy(box.left + x * scale.value - view.left - view.width / 2, box.top + y * scale.value - view.top - view.height / 2);
  }
  function fit() {
    // The outer size, because scroll bars of a zoomed picture take room that is free once it fits.
    if (stage.value) scale.value = Math.min(stage.value.offsetWidth/width.value,stage.value.offsetHeight/height.value);
  }
  async function zoom(e:WheelEvent) {
    if (last || !stage.value || !paint.value) return;
    if (e.shiftKey && dab.value) {
      const step = Math.max(1, Math.round(size.value / 8));
      size.value = Math.min(200, Math.max(1, Number(size.value) + ((e.deltaY || e.deltaX) > 0 ? -step : step)));
      return;
    }
    const el = stage.value;
    const box = paint.value.getBoundingClientRect();
    const x = (e.clientX-box.left)/scale.value, y=(e.clientY-box.top)/scale.value;
    scale.value = Math.max(0.03, Math.min(32, scale.value * (e.deltaY>0 ? 0.85 : 1/0.85)));
    await nextTick();
    if (!paint.value) return;
    const now=paint.value.getBoundingClientRect();
    el.scrollBy(now.left+x*scale.value-e.clientX,now.top+y*scale.value-e.clientY);
  }
  function endPan() { space.value=false; pan=undefined; }
  function keyUp(e:KeyboardEvent) { if(e.code==='Space') endPan(); }
  function linkMask(e:any) {
    if (!visible.value || !vam.value?.editing || frozen.value || last || points.value.length) return;
    const source = editor.vam!.masks.list.find(m=>m.track===e.detail);
    if (!source || items.value.some(m=>m.track===e.detail)) return;
    classKey.value=source.classKey;
    add();
    editor.vam!.masks.link(active.value as IMask, source, editor.vam!.definitionsOf(source.classKey));
    refresh();
  }
  window.addEventListener('keyup',keyUp);
  window.addEventListener('blur',endPan);
  window.addEventListener('vam-mask-link',linkMask);
  onBeforeUnmount(()=>{
    window.removeEventListener('keyup',keyUp);
    window.removeEventListener('blur',endPan);
    window.removeEventListener('vam-mask-link',linkMask);
  });
  function onDown(event: PointerEvent) {
    if(space.value && event.button===0 || event.button===1 || event.button===2) {
      paint.value?.setPointerCapture(event.pointerId);
      pan=[event.clientX,event.clientY];
      return;
    }
    if (!vam.value?.editing || frozen.value || event.button !== 0 || kept(active.value as IMask)) return;
    const [x, y] = at(event);
    if (tool.value === 'polygon' || tool.value === 'cut') {
      const [first] = points.value;
      if (points.value.length > 2 && Math.hypot(first[0] - x, first[1] - y) * scale.value < 9) return finish();
      // Corners sit on the corners of pixels, so a polygon has exact edges.
      points.value = [...points.value, [Math.round(x), Math.round(y)]];
      return;
    }
    // Undo takes a new mask and its first stroke away in one step.
    if (active.value) editor.vam!.masks.remember([active.value as IMask]);
    else add();
    paint.value?.setPointerCapture(event.pointerId);
    editor.vam!.maskInProgress = true;
    last = [x, y];
    drawn = cover.value && tool.value === 'brush' ? new Mask(width.value, height.value) : undefined;
    stroke([x, y]);
  }
  function onMove(event: PointerEvent) {
    if (pan) {
      stage.value?.scrollBy(pan[0]-event.clientX,pan[1]-event.clientY);
      pan=[event.clientX,event.clientY]; return;
    }
    const [x, y] = at(event);
    over.value = true;
    tip.value = [x, y];
    position.value = `${Math.floor(x)}, ${Math.floor(y)}`;
    if (last && !frozen.value && vam.value?.editing) stroke([x, y]);
  }
  function onUp() {
    pan=undefined;
    if (editor.vam) editor.vam.maskInProgress = !!points.value.length;
    if (!last) return;
    last = undefined;
    if (active.value) editor.vam!.masks.touch(active.value as IMask);
    takeOver();
    refresh();
  }
  function stroke(to: number[]) {
    const item = active.value as IMask;
    const width = Math.max(1, Math.round(size.value || 1));
    const from = last as number[];
    item.mask.stroke(from, to, width, tool.value === 'brush' ? 1 : 0, square.value);
    drawn?.stroke(from, to, width, 1, square.value);
    last = to;
    item.changed = true;
    frame.needSave = true;
    const room = width / 2 + 2;
    draw([Math.min(from[0], to[0]) - room, Math.min(from[1], to[1]) - room, Math.max(from[0], to[0]) + room, Math.max(from[1], to[1]) + room]);
  }
  /** The pixels of the stroke or polygon that is being drawn, when it takes them from the other masks */
  let drawn: Mask | undefined;
  function takeOver() {
    if (drawn) editor.vam!.masks.cover(active.value as IMask, drawn, (e) => locks.has(e.track));
    drawn = undefined;
  }
  function finish() {
    if (frozen.value || !vam.value?.editing) return;
    // A double click puts two points on one place, and they stay.
    if (points.value.length && new Set(points.value.map(String)).size < 3) return editor.showMsg(MsgType.warning, 'A polygon needs at least three points');
    if (points.value.length) {
      if (kept(active.value as IMask)) return;
      if (crosses(points.value)) return editor.showMsg(MsgType.warning, 'Two sides of the polygon cross. Take points back with Ctrl+Z and draw them again');
      if (active.value) editor.vam!.masks.remember([active.value as IMask]);
      else add();
      const item = active.value as IMask;
      item.mask.polygon(points.value, tool.value === 'polygon' ? 1 : 0);
      if (tool.value === 'polygon' && cover.value) {
        drawn = new Mask(width.value, height.value);
        drawn.polygon(points.value, 1);
      }
      takeOver();
      changed(item);
    }
    points.value = [];
  }

  // A refused lease or a finished save changes what the list shows.
  watch(points, p => { if (editor.vam) editor.vam.maskInProgress = !!p.length; }, {flush:'sync'});
  watch(busy, () => visible.value && refresh());
  editor.on(Event.FRAME_CHANGE, show);
  onBeforeUnmount(() => editor.off(Event.FRAME_CHANGE, show));
</script>

<style lang="less">
  .vam-mask {
    position: absolute;
    z-index: 20;
    inset: 0;
    display: flex;
    flex-direction: column;
    background: #3a3a3e;

    .position { position:absolute;bottom:4px;left:8px;z-index:1;background:#102534da;color:white;pointer-events:none;padding:3px 6px;border-radius:6px; }
    .retry { background:#80421d; color:white; padding:6px; }
    .stage {
      flex: 1;
      min-height:0;
      overflow: auto;
    }
    .sheet {
      position: relative; margin: auto;
    }
    canvas,
    svg {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      image-rendering: pixelated;
      touch-action: none;
    }
    svg {
      pointer-events: none;
      fill: none;
      stroke: #fff;
      stroke-width: 1.5px;
      polygon { fill: #ffffff33; stroke: none; }
      polyline, line, circle, rect, path { vector-effect: non-scaling-stroke; }
      line { stroke-width: 7px; stroke-linecap: round; }
      line.first { stroke: #57ccef; stroke-width: 12px; }
      .guide { stroke: #ffffffb0; stroke-width: 1px; }
      .dab :first-child { stroke: #000; stroke-width: 3px; }
    }
    .tag {
      position: absolute;
      padding: 0 5px;
      border-radius: 4px;
      line-height: 1.5;
      white-space: nowrap;
      transform: translateY(calc(-100% - 2px));
      pointer-events: none;
      &.on { outline: 2px solid #fff; }
    }
    .stage { cursor: crosshair; }
    .stage.resting { cursor: default; }
    .stage.moving { cursor: grab; }
  }
</style>
