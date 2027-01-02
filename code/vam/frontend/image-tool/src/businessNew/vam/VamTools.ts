import { cloneDeep } from 'lodash';
import { AnnotateObject, Event, IFrame, IUserData, MsgType, Polygon, Tag, utils } from 'image-editor';
import type Editor from '../common/Editor';
import type VamSession from './VamSession';
import { IMAGE_KINDS, ImageKind, areaOf, hits, kindOf, simplified, slicePolygon, toAttrs } from '../../../../shared/shapes';
import { LOCKED, Locks } from '../../../../shared/locks';
import { FOLLOWING, ONE_FRAME, TrackItem, deletion, keyframeProblem, mergeProblem, outsideProblem, redundant, splitProblem } from '../../../../shared/tracks';
import { Definition, Note, Notes, carried, clampOrder, leave, raised, regroup } from '../../../../shared/attributes';
// @ts-ignore
import polygonClip from '../../package/image-editor/lib/polygon-clipping';

interface IItem extends TrackItem {
  object: AnnotateObject;
  image: IFrame;
}
export interface ITrackInfo {
  id: string;
  name: string;
  className: string;
  /** Frames where the object has a shape */
  frames: number[];
  kinds: ImageKind[];
  /** Drawn for one frame only */
  single: boolean;
  group?: number;
}
export type IVamTool =
  | 'delete' | 'merge' | 'split' | 'occluded' | 'outside' | 'keyframe'
  | 'hole' | 'fillHoles' | 'cut' | 'join' | 'slice' | 'simplify' | 'attach';

/**
 * What the buttons of a 2D task do. The interface asks problem() if a button can be used and calls the method.
 * Every method is one step for undo and gives false, with a message, when it did nothing.
 */
export default class VamTools implements Notes {
  private editor: Editor;
  private session: VamSession;
  readonly locks = new Locks();

  constructor(editor: Editor, session: VamSession) {
    this.editor = editor;
    this.session = session;
    editor.cmdManager.refuses = (name, data) => {
      const stop = this.locks.stops(name, data);
      if (stop) editor.showMsg(MsgType.warning, LOCKED);
      return stop;
    };
  }
  lock(ids: string[], on?: boolean) {
    this.locks.set(ids, on);
    this.focus();
    const [object] = this.editor.selection as any[];
    // The corners to drag come and go with the lock.
    if (object && this.session.state.editing) this.editor.emit(Event.SELECT);
    window.dispatchEvent(new CustomEvent('vam-tools-changed'));
  }
  private listed?: Set<string>;
  /** Only these objects are on screen while the results are filtered. Without a list, all are. */
  sift(tracks?: Set<string>) {
    this.listed = tracks;
    this.focus();
  }
  private get frame() {
    return this.editor.getCurrentFrame();
  }
  private get chosen(): any[] {
    return this.editor.selection;
  }
  /** The same tools for one shape, whether it is selected or not */
  of(object: any): VamTools {
    return Object.create(this, { chosen: { value: [object] } });
  }
  private get track(): string {
    return this.chosen[0]?.userData.trackId || '';
  }
  private items(track: string): IItem[] {
    const items: IItem[] = [];
    if (!track) return items;
    this.editor.state.frames.forEach((image) => {
      (this.editor.dataManager.getFrameObject(image.id) || []).forEach((object: any) => {
        const kind = kindOf(object.className);
        if (!kind || object.userData.trackId !== track) return;
        items.push({ kind, frame: image.vamFrame, outside: !!object.userData.outside, computed: !!object.userData.computed, object, image });
      });
    });
    return items;
  }
  /** Like items, but a computed shape that a person moved since the last save counts as drawn. */
  private drawn(track: string): IItem[] {
    return this.items(track).map((e) => ({ ...e, computed: e.computed && this.untouched(e.object) }));
  }
  private untouched(object: AnnotateObject) {
    try {
      return this.session.isComputed(object);
    } catch {
      // The server never gives a shape that cannot be saved, so a person moved it there.
      return false;
    }
  }

  /** Frames where a person decided the box of the object */
  keyframes(track = '') {
    return [...new Set(this.items(track).filter((e) => e.kind !== 'tag2d' && !e.computed).map((e) => e.frame))];
  }

  /** All objects of the task, for the choice of what to merge with */
  tracks(): ITrackInfo[] {
    const all = new Map<string, ITrackInfo>();
    this.editor.state.frames.forEach((image) => {
      (this.editor.dataManager.getFrameObject(image.id) || []).forEach((object: any) => {
        const user = this.editor.getUserData(object);
        const kind = kindOf(object.className);
        if (!kind) return;
        let info = all.get(user.trackId);
        if (!info) {
          const className = this.editor.getClassType(user.classId || '')?.name || '';
          all.set(user.trackId, (info = { id: user.trackId, name: user.trackName, className, frames: [], kinds: [], single: !!user.single, group: user.group }));
        }
        if (!info.kinds.includes(kind)) info.kinds.push(kind);
        if (!user.outside && !info.frames.includes(image.vamFrame)) info.frames.push(image.vamFrame);
      });
    });
    return [...all.values()];
  }

  /** Why nothing can be changed now, or an empty text */
  private blocked() {
    const { editor, session } = this;
    if (!session.state.editing) return 'You are in view mode';
    if (editor.bsState.doing.saving) return 'Saving';
    return session.state.unconfirmed ? 'The last save was not confirmed. Save again' : '';
  }
  /** Why a tool cannot be used now, or an empty text. For merge, other is the object that is taken in. */
  problem(tool: IVamTool, other = ''): string {
    const { editor, session } = this;
    const blocked = this.blocked();
    if (blocked) return blocked;
    const selection = this.chosen;
    if (!selection.length) return 'Select an object';
    if (this.locks.has(other) || selection.some((e) => this.locks.has(e.userData.trackId))) return LOCKED;
    const items = this.items(this.track);
    const now = this.frame.vamFrame;
    const polygons = selection.filter((e) => e instanceof Polygon);
    if (tool !== 'delete' && selection.some((e) => e instanceof Tag)) return 'This does not work on a frame tag';
    if (selection[0].userData.single && FOLLOWING.includes(tool)) return ONE_FRAME;
    switch (tool) {
      case 'merge':
        if (!other) return '';
        if (other === this.track) return 'Select two different objects';
        return mergeProblem(this.drawn(this.track), this.drawn(other)) || this.unfit(selection[0], [...items, ...this.items(other)]);
      case 'split':
        return splitProblem(items, now);
      case 'outside':
        if (selection[0].userData.outside) return '';
        return outsideProblem(this.drawn(this.track), kindOf(selection[0].className) as string, now);
      case 'keyframe':
        if (kindOf(selection[0].className) === 'tag2d') return 'A frame tag belongs to its own frame';
        return keyframeProblem(items, kindOf(selection[0].className) as string, now);
      case 'occluded':
        return selection[0].userData.outside ? 'The object is outside the scene on this frame' : '';
      case 'hole':
      case 'cut':
        return polygons.length < 2 ? 'Select two polygons. Hold Shift to select more' : '';
      case 'join':
        if (polygons.length !== 2 || selection.length !== 2) return 'Select exactly two polygons. Hold Shift to select more';
        return polygons[0].userData.classId === polygons[1].userData.classId ? '' : 'The two polygons have different classes';
      case 'fillHoles':
        return (polygons[0] as Polygon)?.attrs.innerPoints?.length ? '' : 'Select a polygon with a hole';
      case 'simplify':
        return selection.length === 1 && ['polygon2d', 'polyline2d'].includes(kindOf(selection[0].className) as string) ? '' : 'Select one polygon or polyline';
      case 'slice':
        return polygons.length === 1 && selection.length === 1 ? '' : 'Select one polygon';
      default:
        return '';
    }
  }
  /** Why the class of an object cannot keep all these shapes */
  private unfit(object: any, items: IItem[]) {
    const type: any = this.editor.getClassType(object.userData.classId || '');
    const kind = type?.kinds && items.map((e) => e.kind as ImageKind).find((e) => !type.kinds.includes(e));
    return kind ? `Class ${type.name} does not use the ${IMAGE_KINDS[kind].name.toLowerCase()} shape` : '';
  }
  private ready(tool: IVamTool, other = '') {
    const problem = this.problem(tool, other);
    if (problem) this.editor.showMsg(MsgType.warning, problem);
    return !problem;
  }
  private group(step: () => void) {
    this.editor.cmdManager.withGroup(step);
    this.session.markFrames();
    return true;
  }
  private setData(objects: AnnotateObject[], data: IUserData) {
    // A computed shape remembers where the server put it. Another track, or a save before an undo, would lose that.
    objects.forEach((e) => (e.userData as any).computed && ((e.userData as any).dropped = this.session.origin(e)));
    if (objects.length) this.editor.cmdManager.execute('update-user-data', { objects, data });
  }
  private drop(items: IItem[]) {
    items.forEach(({ object, image }) =>
      this.editor.cmdManager.execute('delete-object', { objects: [object], frame: image }),
    );
  }

  /** Classes that take a shape, all classes of objects without one. Tags have classes of their own. */
  classesOf(kind?: ImageKind) {
    return this.editor.state.classTypes.filter((e: any) => (kind === 'tag2d' ? e.tag && e.active : !e.tag && (!kind || e.kinds?.includes(kind))));
  }
  /** The tags of the project, and if the frame has them */
  frameTags() {
    const objects = this.editor.dataManager.getFrameObject(this.frame.id) || [];
    return this.classesOf('tag2d').map((type) => ({ type, object: objects.find((e: any) => e instanceof Tag && e.userData.classId === type.id) }));
  }
  /** Starts to draw. A frame tag has nothing to draw and is there at once. */
  draw(kind: ImageKind) {
    const { editor, session } = this;
    if (kind === 'tag2d' || !session.state.editing || editor.bsState.doing.saving) return false;
    const classes = this.classesOf(kind);
    if (!classes.length) {
      editor.showMsg(MsgType.warning, `No class in this project uses the ${IMAGE_KINDS[kind].name.toLowerCase()} shape`);
      return false;
    }
    session.attachTrack = '';
    if (!classes.some((e) => e.id === editor.state.currentClass)) editor.state.currentClass = classes[0].id;
    editor.selectObject();
    editor.mainView.enableDraw(IMAGE_KINDS[kind].shape);
    return true;
  }
  /** Puts a tag on this frame, or selects it when the frame has it already. Each frame has its own. */
  addTag(classId: string) {
    const { editor } = this;
    const known = this.frameTags().find((e) => e.type.id === classId);
    const problem = known ? this.blocked() : 'The project has no such tag';
    if (problem && !known?.object) {
      editor.showMsg(MsgType.warning, problem);
      return false;
    }
    if (known?.object) {
      editor.selectObject(known.object as any, true);
      return true;
    }
    const type = known!.type;
    const tag = new Tag();
    tag.userData = { classId: type.id, classType: type.name, attrs: {}, single: true } as any;
    editor.initIDInfo(tag);
    const done = this.group(() => {
      editor.cmdManager.execute('add-track', editor.createTrackObj(tag) as any);
      editor.cmdManager.execute('add-object', [tag]);
    });
    editor.selectObject(tag as any, true);
    return done;
  }
  /** The next shape belongs to the chosen object, for example a polygon for a car that has a box. */
  attach(kind: ImageKind) {
    if (kind === 'tag2d' || !this.ready('attach')) return false;
    const { track, session } = this;
    if (this.items(track).some((e) => e.kind === kind && e.frame === this.frame.vamFrame)) {
      this.editor.showMsg(MsgType.warning, `The object already has a ${IMAGE_KINDS[kind].name.toLowerCase()} on this frame`);
      return false;
    }
    this.editor.state.currentClass = this.chosen[0].userData.classId as string;
    if (!this.classesOf(kind).some((e) => e.id === this.editor.state.currentClass)) {
      this.editor.showMsg(MsgType.warning, `The class of this object does not use the ${IMAGE_KINDS[kind].name.toLowerCase()} shape`);
      return false;
    }
    if (!this.draw(kind)) return false;
    session.attachTrack = track;
    return true;
  }

  /** Deletes the chosen objects, or the given ones, on all their frames. A shape has only one. Asks first. */
  async delete(ids = this.chosen.map((e) => e.userData.trackId as string)) {
    const named = this.tracks().filter((e) => ids.includes(e.id));
    const chosen = named.filter((e) => !this.locks.has(e.id));
    let problem = this.blocked() || (chosen.length ? '' : named.length ? LOCKED : 'Select an object');
    if (!problem) {
      const objects = chosen.map((e) => ({ ...e, frames: new Set(this.items(e.id).map((i) => i.frame)).size, tag: e.kinds.every((k) => k === 'tag2d') }));
      try {
        await this.editor.showConfirm(deletion(objects));
      } catch {
        return false;
      }
      problem = this.blocked();
    }
    if (problem) {
      this.editor.showMsg(MsgType.warning, problem);
      return false;
    }
    const items = chosen.flatMap((e) => this.items(e.id));
    this.editor.selectObject();
    return this.group(() => this.drop(items));
  }

  /** Tracks that have no shape on this frame yet, which the next box can go on with */
  missing() {
    const { vamFrame } = this.frame;
    return this.tracks().filter((e) => !e.single && !this.items(e.id).some((i) => i.frame === vamFrame));
  }
  /** Starts a box for the given track, or for a new object */
  resume(track: string) {
    if (!this.draw('box2d')) return;
    this.session.attachTrack = track;
  }
  private focused = false;
  private veiled = new Set<any>();
  /** Objects a person hid one by one, on all frames */
  private closed = new Set<string>();
  isVeiled(track = '') {
    return this.closed.has(track);
  }
  /** Hides objects on all frames, or shows them again. */
  veil(ids: string[], hide = !ids.every((e) => this.closed.has(e))) {
    ids.forEach((e) => (hide ? this.closed.add(e) : this.closed.delete(e)));
    this.focus();
    window.dispatchEvent(new CustomEvent('vam-tools-changed'));
  }
  /** Shows only the chosen objects, or none. Only the screen changes, not the labels. */
  focus(on = this.focused) {
    this.focused = on;
    // The editor asks before the first frame is there.
    if (!this.frame) return;
    const chosen = new Set(this.editor.selection.map((e) => e.userData.trackId));
    ((this.editor.dataManager.getFrameObject(this.frame.id) || []) as any[]).forEach((e) => {
      const track = e.userData?.trackId;
      const locked = this.locks.has(track);
      if (e.draggable) e.draggable(!locked);
      e.editable = !locked;
      if (locked && this.editor.selection[0] === (e as any)) this.editor.mainView.disableEdit();
      const hide = this.closed.has(track) || (!!this.listed && !this.listed.has(track)) || (on && !chosen.has(track));
      if (hide && e.visible()) {
        this.veiled.add(e);
        e.visible(false);
      } else if (!hide && this.veiled.delete(e)) e.visible(true);
    });
  }

  /** Takes every shape of the object other into the chosen object, which keeps its class. */
  merge(other: string) {
    if (!other || !this.ready('merge', other)) return false;
    const { editor, track } = this;
    const { classId, classType, trackName } = editor.getUserData(this.chosen[0]);
    const [own, taken] = [this.drawn(track), this.drawn(other)];
    const extra = redundant(own, taken);
    const rest = taken.filter((e) => !extra.includes(e));
    const moved = rest.map((e) => e.object);
    const done = this.group(() => {
      this.drop(extra);
      this.setData(moved, { trackId: track, trackName, classId, classType, ...this.about(track) } as any);
      this.setData([...own, ...taken.filter((e) => !extra.includes(e))].map((e) => e.object), { single: false } as any);
    });
    editor.showMsg(MsgType.success, 'The two objects were merged');
    return done;
  }
  /** A shape of one frame becomes an object that can go on in other frames. */
  follow() {
    if (!this.ready('delete')) return false;
    const objects = this.chosen.filter((e: any) => e.userData.single);
    return !!objects.length && this.group(() => this.setData(objects, { single: false } as any));
  }
  /** The chosen object ends before this frame and goes on as a new object. */
  split() {
    if (!this.ready('split')) return false;
    const { editor, track } = this;
    const now = this.frame.vamFrame;
    const { classId, classType } = editor.getUserData(this.chosen[0]);
    const later = this.drawn(track).filter((e) => e.frame >= now);
    const fresh = { trackId: utils.createTrackId(), trackName: editor.getId(), classId, classType };
    const done = this.group(() => {
      editor.cmdManager.execute('add-track', [{ ...fresh }] as any);
      this.setData(later.map((e) => e.object), fresh);
      // The new object starts here, so this box has to be a key frame.
      this.setData(later.filter((e) => e.frame === now).map((e) => e.object), { computed: false } as any);
    });
    editor.showMsg(MsgType.success, `The object was split at frame ${now}`);
    return done;
  }

  /** Hidden behind something on this frame. The shape stays. */
  toggleOccluded() {
    if (!this.ready('occluded')) return false;
    const objects = this.chosen.filter((e) => !e.userData.outside);
    const occluded = !objects[0].userData.occluded;
    return this.group(() => this.setData(objects, { occluded, computed: false } as any));
  }
  /** A computed box becomes a key frame, a key frame between two others becomes a computed box. */
  toggleKeyframe() {
    if (!this.ready('keyframe')) return false;
    const [object] = this.chosen;
    const { computed, occluded, values, z } = object.userData as any;
    if (computed) return this.group(() => this.setData([object], { computed: false } as any));
    const attrs = object.attrs as any;
    const now: any = {};
    ['x', 'y', 'width', 'height', 'rotation', 'points', 'innerPoints'].filter((e) => e in attrs).forEach((e) => (now[e] = cloneDeep(attrs[e])));
    const { session, frame } = this;
    const served = () => session.served(object);
    return this.group(() => {
      // The shape goes where the server has it computed. Without that nothing moves until a save puts it there.
      // Redo asks again, because a save in between may have brought a new one.
      this.editor.cmdManager.execute('update-transform', {
        objects: [object],
        get transforms() {
          const shape = served();
          return [{ ...cloneDeep(now), ...(shape && toAttrs(kindOf(object.className) as ImageKind, shape)) }];
        },
      } as any);
      this.setData([object], {
        computed: true,
        get occluded() {
          return (served() || { occluded }).occluded;
        },
        get values() {
          const shape = served();
          return shape ? { ...shape.attributes } : values;
        },
        get z() {
          const shape = served();
          return shape ? shape.z || 0 : z;
        },
        get dropped() {
          return { frame: frame.vamFrame, ...session.geometry(object), occluded: !!this.occluded, outside: false };
        },
      } as any);
    });
  }
  /** Out of the scene on this frame. The shape is kept faint until the page is loaded again. */
  toggleOutside() {
    if (!this.ready('outside')) return false;
    const [object] = this.chosen;
    const outside = !object.userData.outside;
    return this.group(() => this.setData([object], { outside, computed: false, ...(outside ? { occluded: false } : {}) }));
  }

  hole() {
    return this.ready('hole') && this.run('holeSelection');
  }
  fillHoles() {
    return this.ready('fillHoles') && this.run('removeHoleSelection');
  }
  /** Cuts the first chosen polygon out of the others, or the others out of the first. */
  cut(first = false) {
    return this.ready('cut') && this.run(first ? 'cutSelectionFirst' : 'cutSelectionOther');
  }
  private run(action: any) {
    this.editor.actionManager.execute(action);
    this.session.markFrames();
    return true;
  }

  private rings(polygon: Polygon) {
    const { points, holes = [] } = this.session.geometry(polygon);
    return { points: points as number[][], holes };
  }
  private reshape(polygon: Polygon, points: number[][], holes: number[][][]) {
    const vectors = (ring: number[][]) => ring.map(([x, y]) => ({ x, y }));
    const transforms = {
      x: 0,
      y: 0,
      points: vectors(points),
      ...(polygon instanceof Polygon ? { innerPoints: holes.map((e) => ({ points: vectors(e) })) } : {}),
    };
    this.editor.cmdManager.execute('update-transform', { objects: polygon, transforms });
  }
  /** Takes corners away that hardly change the shape. Doing it again takes away more. */
  simplify() {
    if (!this.ready('simplify')) return false;
    const { editor } = this;
    const [object] = this.chosen as any[];
    const closed = object instanceof Polygon;
    const { points = [], holes = [] } = this.session.geometry(object) as any;
    const least = closed ? 3 : 2;
    for (let tolerance = 1; tolerance <= 16; tolerance *= 2) {
      const fewer = simplified(points, tolerance, closed);
      if (fewer.length === points.length) continue;
      if (fewer.length < least || (closed && areaOf(fewer) < 1)) break;
      const done = this.group(() => this.reshape(object, fewer, holes));
      editor.selectObject(object, true);
      editor.showMsg(MsgType.success, `${points.length} points became ${fewer.length}`);
      return done;
    }
    editor.showMsg(MsgType.warning, 'The shape has no points that can be left out');
    return false;
  }
  /** Makes one polygon of two that touch. The first one stays. */
  join() {
    if (!this.ready('join')) return false;
    const { editor } = this;
    const [first, second] = this.chosen as Polygon[];
    const shapes = [first, second].map((e) => {
      const { points, holes } = this.rings(e);
      return [points, ...holes];
    });
    const result = polygonClip.union(shapes[0] as any, shapes[1] as any) as any[];
    if (result.length !== 1) {
      editor.showMsg(MsgType.warning, 'The two polygons do not touch, so they cannot be joined');
      return false;
    }
    // The library repeats the first corner at the end of a ring.
    const [points, ...holes] = result[0].map((ring: number[][]) => ring.slice(0, -1));
    const done = this.group(() => {
      this.reshape(first, points, holes);
      editor.cmdManager.execute('delete-object', [second]);
    });
    editor.selectObject(first, true);
    return done;
  }
  /** Cuts the chosen polygon along a line in pixels of the image. The smaller piece becomes a new object. */
  slice(line: number[][]) {
    if (!this.ready('slice')) return false;
    const { editor } = this;
    const [polygon] = this.chosen as Polygon[];
    const { points, holes } = this.rings(polygon);
    let pieces;
    try {
      pieces = slicePolygon(points, holes, line);
    } catch (e: any) {
      editor.showMsg(MsgType.warning, e.message);
      return false;
    }
    const [large, small] = pieces;
    const piece = new Polygon({
      points: small.points.map(([x, y]) => ({ x, y })),
      innerPoints: small.holes.map((hole) => ({ points: hole.map(([x, y]) => ({ x, y })) })),
    });
    const { classId, classType } = editor.getUserData(polygon);
    piece.userData = { classId, classType, attrs: {}, single: !!(polygon.userData as any).single, ...cloneDeep(utils.pickAttrs(polygon.userData, ['fixed', 'values', 'z', 'group'])) } as any;
    editor.initIDInfo(piece);
    editor.mainView.updateObjectByUserData(piece);
    const done = this.group(() => {
      this.reshape(polygon, large.points, large.holes);
      editor.cmdManager.execute('add-track', editor.createTrackObj(piece) as any);
      editor.cmdManager.execute('add-object', [piece]);
    });
    editor.selectObject(polygon, true);
    return done;
  }

  /** What holds for the whole object, for a new shape of it */
  about(track: string) {
    const known: any = this.items(track)[0]?.object.userData;
    return known ? { fixed: { ...known.fixed }, group: known.group } : {};
  }
  note(): Note | undefined {
    const [object] = this.chosen as any[];
    const kind = object && kindOf(object.className);
    if (!kind) return undefined;
    const { fixed = {}, values = {}, z = 0, group, classId } = object.userData;
    return { definitions: this.session.definitions(classId), fixed, values, z: kind === 'tag2d' ? undefined : z, group };
  }
  setAttribute({ key, mutable }: Definition, value: any) {
    if (!this.ready('delete')) return false;
    const field = mutable ? 'values' : 'fixed';
    const read = (e: IItem) => (e.object.userData as any)[field]?.[key];
    const items = this.items(this.track);
    const now = this.frame.vamFrame;
    const objects = (mutable ? carried(items, now, read) : items).map((e) => e.object);
    const data = objects.map((e: any) => ({ [field]: { ...e.userData[field], [key]: value } }));
    return this.group(() => {
      this.setData(objects, data as any);
      if (mutable) this.setData(items.filter((e) => e.frame === now).map((e) => e.object), { computed: false } as any);
    });
  }
  setOrder(z: number) {
    if (!this.ready('delete')) return false;
    const chosen = this.chosen[0];
    const kind = kindOf(chosen.className);
    if (kind === 'tag2d') return false;
    const items = this.items(this.track).filter((e) => e.kind === kind);
    const objects = carried(items, this.frame.vamFrame, (e) => (e.object.userData as any).z || 0).map((e) => e.object);
    return this.group(() => {
      this.setData(objects, { z: clampOrder(z) } as any);
      this.setData([chosen], { computed: false } as any);
    });
  }
  raise(direction: 1 | -1) {
    if (!this.ready('delete')) return false;
    const chosen = this.chosen[0];
    const shapes = (this.editor.dataManager.getFrameObject(this.frame.id) || []) as any[];
    const others = shapes.filter((e) => e !== chosen && !(e instanceof Tag)).map((e) => e.userData.z || 0);
    const own = (chosen.userData as any).z || 0;
    const z = raised(own, others, direction);
    if (z !== own) return this.setOrder(z);
    this.editor.showMsg(MsgType.warning, direction > 0 ? 'The shape is already on top' : 'The shape is already at the bottom');
    return false;
  }
  neighbours() {
    const now = this.frame.vamFrame;
    return this.tracks()
      .filter((e) => e.id !== this.track && e.frames.includes(now) && e.kinds.some((k) => k !== 'tag2d'))
      .map((e) => ({ id: e.id, title: `#${e.name}`, group: e.group }));
  }
  private setGroups(change: Map<string, number | undefined>) {
    if ([...change.keys()].some((e) => this.locks.has(e))) {
      this.editor.showMsg(MsgType.warning, LOCKED);
      return false;
    }
    return this.group(() =>
      change.forEach((group, track) => this.setData(this.items(track).map((e) => e.object), { group } as any)),
    );
  }
  toggleGroup(id: string) {
    return this.ready('delete') && this.setGroups(regroup(this.tracks(), this.track, id));
  }
  leaveGroup() {
    return this.ready('delete') && this.setGroups(leave(this.tracks(), this.track));
  }

  /** The topmost shape at a point of the image */
  /** Brings an object close, with some room around it */
  zoomTo(object: any) {
    const view = this.editor.mainView as any;
    const { stage } = view;
    const box = object.getClientRect({ relativeTo: stage, skipStroke: true });
    const scale = Math.min(20, (stage.width() * 0.5) / Math.max(1, box.width), (stage.height() * 0.5) / Math.max(1, box.height));
    view.zoomTo(scale, { x: 0, y: 0 });
    this.lookAt(box.x + box.width / 2, box.y + box.height / 2);
  }
  /** Moves a point of the image to the middle */
  lookAt(x: number, y: number) {
    const { stage } = this.editor.mainView;
    const scale = stage.scaleX();
    stage.position({ x: stage.width() / 2 - x * scale, y: stage.height() / 2 - y * scale });
  }
  at(x: number, y: number): AnnotateObject | undefined {
    const reach = 6 / this.editor.mainView.stage.scaleX();
    const objects = (this.editor.dataManager.getFrameObject(this.frame.id) || []) as any as AnnotateObject[];
    const order = (e: any) => e.userData.z || 0;
    return objects.slice().reverse().sort((a, b) => order(b) - order(a)).find((e) => {
      const kind = kindOf(e.className);
      return kind && !e.userData.outside && e.showVisible && hits(kind, e.attrs as any, x, y, reach);
    });
  }
}
