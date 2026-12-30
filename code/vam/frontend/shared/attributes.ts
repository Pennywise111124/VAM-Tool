/** Attributes of a class, drawing order and groups. The rules both editors and the masks share. */
export interface Definition {
  key: string;
  name: string;
  type: 'select' | 'radio' | 'checkbox' | 'number' | 'text';
  /** May differ between the frames of one object */
  mutable: boolean;
  /** Choices, or the range of a number */
  options: any;
  default: any;
  /** False when the project no longer uses it. Values already given are kept. */
  active: boolean;
}
export type Values = Record<string, any>;
/** What the panel shows of the chosen object */
export interface Note {
  definitions: Definition[];
  fixed: Values;
  values: Values;
  /** Left out where nothing lies in front of anything else */
  z?: number;
  group?: number;
}
/** What the panel and the tool column can do with the chosen object */
export interface Notes {
  note(): Note | undefined;
  setAttribute(definition: Definition, value: any): boolean;
  setOrder?(z: number): boolean;
  /** In front of (1) or behind (-1) everything else on the frame */
  raise?(direction: 1 | -1): boolean;
  /** Other objects on this frame */
  neighbours(): { id: string; title: string; group?: number }[];
  /** Puts another object into the group of the chosen one, or takes it out. */
  toggleGroup(id: string): boolean;
  leaveGroup(): boolean;
}
export const MAX_ORDER = 100000;

export function valid({ type, options }: Definition, value: any): boolean {
  if (type === 'checkbox') return typeof value === 'boolean';
  if (type === 'text') return typeof value === 'string' && value.length <= 1000;
  if (type === 'number') return typeof value === 'number' && Number.isFinite(value) && value >= options.min && value <= options.max;
  return options.includes(value);
}
/** Values in the order of the class: defaults where nothing was given, nothing the class does not know. */
export function fill(definitions: Definition[], values: Values = {}, mutable?: boolean): Values {
  const filled: Values = {};
  definitions.forEach((e) => {
    if (mutable !== undefined && e.mutable !== mutable) return;
    if (e.key in values && valid(e, values[e.key])) filled[e.key] = values[e.key];
    else if (e.active) filled[e.key] = e.default;
  });
  return filled;
}
export function same(definitions: Definition[], a?: Values, b?: Values, mutable?: boolean) {
  return JSON.stringify(fill(definitions, a, mutable)) === JSON.stringify(fill(definitions, b, mutable));
}

/** Adds what a person said about the shape to its key frame, and gives before back when nothing changed. */
export function noted<T extends { attributes?: Values; z?: number }>(
  definitions: Definition[],
  shape: T,
  before: T | undefined,
  data: any,
  ordered: boolean,
): T {
  const kept = same(definitions, before?.attributes, data.values, true) && (!ordered || (before?.z || 0) === (data.z || 0));
  if (shape === before && kept) return shape;
  const result = { ...shape };
  delete result.attributes;
  delete result.z;
  const attributes = fill(definitions, data.values, true);
  if (Object.keys(attributes).length) result.attributes = attributes;
  if (ordered) result.z = data.z || 0;
  return result;
}

/**
 * A change holds from this frame on, up to the first later frame with another value, as in CVAT.
 * Items are the shapes of one object.
 */
export function carried<T extends { frame: number }>(items: T[], now: number, read: (item: T) => any): T[] {
  const later = items.filter((e) => e.frame >= now).sort((a, b) => a.frame - b.frame);
  const old = later.length ? read(later[0]) : undefined;
  const stop = later.findIndex((e) => read(e) !== old);
  return stop < 0 ? later : later.slice(0, stop);
}

/** The order that puts a shape in front of or behind the others, or the same number when it is there already */
export function raised(z: number, others: number[], direction: 1 | -1) {
  if (!others.length) return z;
  const edge = direction > 0 ? Math.max(...others) : Math.min(...others);
  if (direction > 0 ? z > edge : z < edge) return z;
  return Math.max(-MAX_ORDER, Math.min(MAX_ORDER, edge + direction));
}
export function clampOrder(value: number) {
  return Math.max(-MAX_ORDER, Math.min(MAX_ORDER, Math.round(value) || 0));
}

/**
 * Who gets which group when another object is added to the group of the chosen one or taken out.
 * A group with a single object left is no group.
 */
export function regroup(all: { id: string; group?: number }[], chosen: string, other: string): Map<string, number | undefined> {
  const groupOf = (id: string) => all.find((e) => e.id === id)?.group;
  const group = groupOf(chosen);
  const change = new Map<string, number | undefined>();
  if (group && groupOf(other) === group) change.set(other, undefined);
  else {
    const next = group || Math.max(0, ...all.map((e) => e.group || 0)) + 1;
    change.set(chosen, next);
    change.set(other, next);
  }
  const after = (e: { id: string; group?: number }) => (change.has(e.id) ? change.get(e.id) : e.group);
  all.forEach((e) => {
    const now = after(e);
    if (now && all.filter((x) => after(x) === now).length < 2) change.set(e.id, undefined);
  });
  return change;
}
/** The same for an object that leaves its group */
export function leave(all: { id: string; group?: number }[], chosen: string): Map<string, number | undefined> {
  const group = all.find((e) => e.id === chosen)?.group;
  const change = new Map<string, number | undefined>();
  if (!group) return change;
  change.set(chosen, undefined);
  const rest = all.filter((e) => e.group === group && e.id !== chosen);
  if (rest.length === 1) change.set(rest[0].id, undefined);
  return change;
}

/** A key for the data, made from a name in Vietnamese */
export function keyFrom(name: string, taken: string[]) {
  const plain = name.toLowerCase().replace(/\u0111/g, 'd').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  let base = plain.replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
  if (!/^[a-z]/.test(base)) base = `a_${base}`;
  base = base.slice(0, 28).replace(/_+$/, '');
  let key = base;
  for (let n = 2; taken.includes(key); n++) key = `${base}_${n}`;
  return key;
}
