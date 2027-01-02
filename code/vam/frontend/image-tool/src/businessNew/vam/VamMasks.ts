import { Source, afterEdit } from '../../../../shared/results';
import { v4 as uuid } from 'uuid';
import { Mask } from '../../../../shared/mask';
import { Definition, Values, carried, clampOrder, fill, leave, raised, regroup } from '../../../../shared/attributes';
import type { WorkClock } from '../../../../shared/worktime';
import { vamFile, vamUpload } from '../../../../shared/vam';

/** What a person said about a mask, apart from its pixels */
interface INotes {
  /** Both sorts of attributes, because a mask lies on one frame */
  attributes: Values;
  group?: number;
  z: number;
}
export interface IMask extends INotes {
  id: string;
  /** 0 until the server has it */
  rev: number;
  source: Source;
  frame: number;
  classKey: string;
  track: string;
  mask: Mask;
  /** The pixels differ from the server */
  changed: boolean;
  /** Only the notes differ from the server */
  noted: boolean;
}
export interface IMaskChange {
  ops: any[];
  /** New id of each mask that is sent. The server never takes a deleted id again. */
  ids: Map<IMask, string>;
  removed: IMask[];
  /** Working time in ops */
  times: Map<IMask, number>;
}

interface IStep {
  list: IMask[];
  /** Pixels of the masks that the step changes. All others only need their place in the list. */
  pixels: Map<IMask, Uint8Array>;
  notes: Map<IMask, INotes>;
  classes: Map<IMask, IClass>;
}
type IClass = Pick<IMask, 'classKey' | 'track'>;
const notesOf = ({ attributes, group, z }: INotes): INotes => ({ attributes: { ...attributes }, group, z });
const HISTORY = 20;

/** The masks of one camera in a mask2d task. A changed mask is sent as a delete and a create with a new file. */
export default class VamMasks {
  list: IMask[] = [];
  private removed: IMask[] = [];
  private taskId: string;
  private past: IStep[] = [];
  private future: IStep[] = [];

  constructor(taskId: string, private clock?: WorkClock<IMask>) {
    this.taskId = taskId;
  }
  /** A person changed these masks just now. The methods here call it, a brush stroke calls it when it ends. */
  touch(...items: IMask[]) {
    this.clock?.touch(...items.map((e) => () => e));
  }
  async load(labels: any[]) {
    this.removed = [];
    this.clearHistory();
    const taken = new Set(labels.map((e) => e.track));
    this.list = await Promise.all(
      labels.map(async (e) => {
        const path = `/tasks/${this.taskId}/annotations/${encodeURIComponent(e.id)}/mask?rev=${e.rev}`;
        const mask = await Mask.fromPng(await vamFile(path));
        const { frame, attributes = {}, group, z = 0 } = e.data;
        return { id: e.id, rev: e.rev, source: e.source, frame, classKey: e.class, track: e.track || (taken.has(e.id) ? uuid() : e.id), mask, attributes, group, z, changed: false, noted: false };
      }),
    );
  }
  private step(items: Iterable<IMask>): IStep {
    return {
      list: this.list,
      pixels: new Map([...items].map((e) => [e, e.mask.pixels.slice()])),
      notes: new Map(this.list.map((e) => [e, notesOf(e)])),
      classes: new Map(this.list.map((e) => [e, { classKey: e.classKey, track: e.track }])),
    };
  }
  /** Call before a change, with the masks whose pixels it changes. */
  remember(items: IMask[] = []) {
    this.touch(...items);
    this.past = [...this.past, this.step(items)].slice(-HISTORY);
    this.future = [];
  }
  clearHistory() {
    this.past = [];
    this.future = [];
  }
  get canUndo() {
    return this.past.length > 0;
  }
  get canRedo() {
    return this.future.length > 0;
  }
  /** Goes one step back or forward and gives a mask that changed, or undefined when there was no step. */
  restore(redo = false): IMask | undefined {
    const [from, to] = redo ? [this.future, this.past] : [this.past, this.future];
    const step = from.pop();
    if (!step) return undefined;
    to.push(this.step(step.pixels.keys()));
    const now = this.list;
    this.list = step.list;
    now.forEach((e) => {
      if (e.rev && !this.list.includes(e)) this.removed.push(e);
    });
    this.removed = this.removed.filter((e) => !this.list.includes(e));
    step.pixels.forEach((pixels, item) => {
      item.mask.pixels = pixels;
      item.changed = true;
      this.touch(item);
    });
    let described: IMask | undefined;
    step.classes.forEach((before, item) => {
      if (before.track === item.track) return;
      Object.assign(item, before, { changed: true });
      this.touch(item);
      described = described || item;
    });
    step.notes.forEach((notes, item) => {
      if (JSON.stringify(notes) === JSON.stringify(notesOf(item))) return;
      Object.assign(item, notes, { noted: true });
      this.touch(item);
      described = described || item;
    });
    if (described && !step.pixels.size) return described;
    return [...step.pixels.keys()].find((e) => this.list.includes(e)) || this.list.find((e) => !now.includes(e));
  }

  /** Paints other into item and deletes other. */
  join(item: IMask, other: IMask) {
    if (item === other || item.frame !== other.frame) throw new Error('Select two masks on the same frame');
    if (item.classKey !== other.classKey) throw new Error('The two masks have different classes');
    this.remember([item]);
    item.mask.add(other.mask);
    item.changed = true;
    this.remove(other);
  }
  /** Takes what was just drawn on item away from the other masks of the frame, as a part of the step that is already remembered. */
  cover(item: IMask, { pixels }: Mask, stays: (other: IMask) => boolean) {
    this.list.forEach((e) => {
      if (e === item || e.frame !== item.frame || stays(e)) return;
      const own = e.mask.pixels;
      if (!own.some((on, i) => on && pixels[i])) return;
      this.past[this.past.length - 1]?.pixels.set(e, own.slice());
      pixels.forEach((on, i) => {
        if (on) own[i] = 0;
      });
      e.changed = true;
      this.touch(e);
      if (e.mask.empty) this.remove(e);
    });
  }
  /** Gives the object another class on all its frames. Its name says the class, so it gets a new one. */
  setClass(item: IMask, classKey: string) {
    if (item.classKey === classKey) return false;
    this.remember();
    const track = `${classKey}-${uuid().slice(0, 8)}`;
    const items = this.same(item);
    items.forEach((e) => Object.assign(e, { classKey, track, changed: true }));
    this.touch(...items);
    return true;
  }
  /** Cuts along a line in pixels of the image, or takes separate parts from each other. The smaller pieces become a new object, which is given back. */
  slice(item: IMask, line: number[][]): IMask {
    const { width, height, pixels } = item.mask;
    const kept = new Mask(width, height, pixels);
    const rest = kept.slice(line);
    if (!rest) throw new Error('Draw the line right across the mask, or between its separate parts');
    this.remember([item]);
    item.mask.pixels = kept.pixels;
    item.changed = true;
    const piece = this.add(item.frame, item.classKey, width, height);
    piece.mask.pixels = rest.pixels;
    Object.assign(piece, notesOf(item));
    return piece;
  }
  add(frame: number, classKey: string, width: number, height: number): IMask {
    const id = uuid();
    const mask = new Mask(width, height);
    const track = `${classKey}-${id.slice(0, 8)}`;
    const item: IMask = { id, rev: 0, source: 'manual', frame, classKey, track, mask, attributes: {}, z: 0, changed: true, noted: false };
    // A new list each time, because a step of the history keeps the old one.
    this.list = [...this.list, item];
    this.touch(item);
    return item;
  }
  /** Every mask of the same object */
  private same(item: IMask) {
    return this.list.filter((e) => e.track === item.track);
  }
  private describe(items: IMask[], change: (item: IMask) => Partial<INotes>) {
    if (!items.length) return false;
    this.remember();
    items.forEach((e) => Object.assign(e, change(e), { noted: true }));
    this.touch(...items);
    return true;
  }
  /** Makes item one more mask of the object source, with everything that holds for the whole object. */
  link(item: IMask, source: IMask, definitions: Definition[]) {
    item.track = source.track;
    item.group = source.group;
    item.attributes = fill(definitions, source.attributes, false);
  }
  setAttribute(item: IMask, { key, mutable }: Definition, value: any) {
    const items = mutable ? carried(this.same(item), item.frame, (e) => e.attributes[key]) : this.same(item);
    return this.describe(items, (e) => ({ attributes: { ...e.attributes, [key]: value } }));
  }
  setOrder(item: IMask, z: number) {
    return this.describe(carried(this.same(item), item.frame, (e) => e.z), () => ({ z: clampOrder(z) }));
  }
  /** Gives false when the mask is in front of or behind all others already. */
  raise(item: IMask, direction: 1 | -1) {
    const others = this.list.filter((e) => e !== item && e.frame === item.frame).map((e) => e.z);
    const z = raised(item.z, others, direction);
    return z !== item.z && this.setOrder(item, z);
  }
  /** Who gets which group. Without other the object leaves its group. */
  groupChange(item: IMask, other?: string) {
    const all = [...new Map(this.list.map((e) => [e.track, { id: e.track, group: e.group }])).values()];
    return other ? regroup(all, item.track, other) : leave(all, item.track);
  }
  setGroup(item: IMask, other?: string) {
    const change = this.groupChange(item, other);
    return this.describe(
      this.list.filter((e) => change.has(e.track)),
      (e) => ({ group: change.get(e.track) }),
    );
  }
  remove(item: IMask) {
    this.list = this.list.filter((e) => e !== item);
    if (item.rev) this.removed.push(item);
    this.touch(item);
  }
  /** A saved mask has nothing left. It has to be drawn again or deleted before a save. */
  get hasErased() {
    return this.list.some((e) => e.changed && e.rev > 0 && e.mask.empty);
  }
  /** Frames that differ from the server */
  get frames() {
    return new Set([...this.list.filter((e) => e.changed || e.noted), ...this.removed].map((e) => e.frame));
  }

  async change(camera: string, leaseId: string, definitions: (classKey: string) => Definition[]): Promise<IMaskChange> {
    // A new mask that nobody painted is nothing.
    this.list = this.list.filter((e) => e.rev || !e.mask.empty);
    const change: IMaskChange = { ops: [], ids: new Map(), removed: [...this.removed], times: new Map() };
    /** Label of each operation that carries the time of a mask. Deleting the old file of a changed mask carries none. */
    const timed = new Map<string, IMask>(this.removed.map((e) => [e.id, e]));
    const drop = ({ id, rev }: IMask) => change.ops.push({ op: 'delete', scope: 'object', id, base_rev: rev });
    const changed = this.list.filter((e) => e.changed);
    const empty = changed.find((e) => e.mask.empty);
    if (empty) throw new Error(`Mask ${empty.track} on frame ${empty.frame} is empty. Draw it or delete it`);
    this.removed.forEach(drop);
    const notes = (e: IMask) => ({ attributes: fill(definitions(e.classKey), e.attributes), group: e.group || null, z: e.z });
    this.list
      .filter((e) => e.noted && !e.changed)
      .forEach((e) => {
        change.ops.push({ op: 'update', id: e.id, base_rev: e.rev, data: notes(e) });
        change.ids.set(e, e.id);
        timed.set(e.id, e);
      });
    for (const item of changed) {
      const { width, height } = item.mask;
      const id = uuid();
      const path = `/tasks/${this.taskId}/uploads/${id}.png`;
      const { upload_id } = await vamUpload(path, await item.mask.toPng(), leaseId);
      if (item.rev) drop(item);
      change.ops.push({
        op: 'create',
        base_rev: 0,
        id,
        kind: 'mask2d',
        frame: item.frame,
        class: item.classKey,
        track: item.track,
        source: 'manual',
        data: { camera, upload_id, width, height, ...notes(item) },
      });
      change.ids.set(item, id);
      timed.set(id, item);
    }
    if (this.clock) change.times = this.clock.note(change.ops, (op) => timed.get(op.id));
    return change;
  }
  saved({ ids, removed }: IMaskChange, revs: Map<string, number>) {
    // New pixels are a new label, which is sent as drawn by hand.
    ids.forEach((id, item) => (item.source = id === item.id ? afterEdit(item.source) : 'manual'));
    ids.forEach((id, item) => Object.assign(item, { id, rev: revs.get(id) || 1, changed: false, noted: false }));
    // The server never takes a deleted id again. If undo brings such a mask back, it is a new one.
    removed.forEach((e) => Object.assign(e, { rev: 0, source: 'manual', changed: true }));
    this.removed = this.removed.filter((e) => !removed.includes(e));
  }
}
