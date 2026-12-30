/** Finding objects in the results of a frame. The bar, the 3D and the 2D list share these rules. */
import { Definition, fill } from './attributes';

export type State = '' | 'track' | 'shape' | 'keyframe' | 'computed' | 'occluded' | 'outside' | 'hidden' | 'locked';
export interface Filter {
  text: string;
  classId: string;
  state: State;
  /** Key of an attribute, and the value to look for as text */
  attribute: string;
  value: string;
  order: 'id' | '-id';
}
/** What the filter looks at */
export interface Entry {
  track: string;
  name: string;
  classId: string;
  /** Out of userData, or of a mask */
  data: any;
  hidden: boolean;
  locked: boolean;
}
export const EMPTY: Filter = { text: '', classId: '', state: '', attribute: '', value: '', order: 'id' };
export const STATES: { key: State; name: string }[] = [
  { key: '', name: 'Any' }, { key: 'track', name: 'Track' }, { key: 'shape', name: 'Shape' },
  { key: 'keyframe', name: 'Keyframe' }, { key: 'computed', name: 'Filled in' }, { key: 'occluded', name: 'Occluded' },
  { key: 'outside', name: 'Outside' }, { key: 'hidden', name: 'Hidden' }, { key: 'locked', name: 'Locked' },
];

export function isEmpty({ text, classId, state, attribute, value }: Filter) {
  return !text.trim() && !classId && !state && !(attribute && value !== '');
}

/** True when an entry is listed. The definitions are those of its class. */
export function matches(filter: Filter, entry: Entry, definitions: Definition[]): boolean {
  const { data } = entry;
  const text = filter.text.trim().replace(/^#/, '').toLowerCase();
  if (text && !entry.name.toLowerCase().includes(text)) return false;
  if (filter.classId && entry.classId !== filter.classId) return false;
  switch (filter.state) {
    case 'track': if (data.single) return false; break;
    case 'shape': if (!data.single) return false; break;
    case 'keyframe': if (data.computed || data.single) return false; break;
    case 'computed': if (!data.computed) return false; break;
    case 'occluded': if (!data.occluded) return false; break;
    case 'outside': if (!data.outside) return false; break;
    case 'hidden': if (!entry.hidden) return false; break;
    case 'locked': if (!entry.locked) return false; break;
  }
  if (!filter.attribute || filter.value === '') return true;
  const definition = definitions.find((e) => e.key === filter.attribute);
  if (!definition) return false;
  const value = fill([definition], definition.mutable ? data.values : data.fixed)[definition.key];
  if (definition.type === 'text') return String(value ?? '').toLowerCase().includes(filter.value.trim().toLowerCase());
  return definition.type === 'number' ? value === Number(filter.value) : String(value) === filter.value;
}
/** Numbers in names count as numbers, so 2 comes before 10. */
export function sorted<T>(items: T[], name: (item: T) => string, order: Filter['order']): T[] {
  const list = items.slice().sort((a, b) => name(a).localeCompare(name(b), undefined, { numeric: true }));
  return order === 'id' ? list : list.reverse();
}
/** The attributes of all classes on the frame, each key once */
export function united(lists: Definition[][]): Definition[] {
  const all = new Map<string, Definition>();
  lists.flat().filter((e) => e.active).forEach((e) => {
    const known = all.get(e.key);
    if (!known) all.set(e.key, e);
    else if (Array.isArray(e.options) && Array.isArray(known.options))
      all.set(e.key, { ...known, options: [...new Set([...known.options, ...e.options])] });
  });
  return [...all.values()];
}
