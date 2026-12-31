import { reactive, ref, watch } from 'vue';
import { Note, fill } from './attributes';

const PLACE = 'vam-settings';
export const SPEEDS = { Slowest: 2000, Slow: 1000, Usual: 500, Fast: 250, Fastest: 100 };
export const TEXTS = { id: 'ID', class: 'Class', attributes: 'Attributes', size: 'Size' };
/** Settings that every labeling page shares, with their usual values. What the tool column offers is not here. */
export const USUAL = {
  autosave: true,
  minutes: 1,
  step: 10,
  speed: 'Usual' as keyof typeof SPEEDS,
  keepZoom: true,
  /** What is written on an object */
  text: ['id', 'class'] as (keyof typeof TEXTS)[],
  textSize: 14,
  /** Text on the 3D boxes, off because boxes are close together in a point cloud */
  names: false,
  saturation: 0,
  /** Percent, for the objects that are not selected */
  fillOthers: 5,
  pointSize: 5,
};
export type Settings = typeof USUAL;
export const LIMITS: Record<string, [number, number]> = {
  minutes: [1, 60], step: [2, 100], textSize: [8, 20], saturation: [-100, 100], fillOthers: [0, 80], pointSize: [2, 10],
};
const fresh = (): Settings => ({ ...USUAL, text: [...USUAL.text] });

export function limited(key: string, value: number) {
  const [low, high] = LIMITS[key];
  return Math.min(high, Math.max(low, Math.round(value)));
}
/** Takes over what was saved, but only values that make sense. */
export function merged(saved: any): Settings {
  const all: any = fresh();
  Object.keys(USUAL).forEach((key) => {
    const value = saved?.[key];
    if (key === 'text') {
      if (Array.isArray(value)) all.text = Object.keys(TEXTS).filter((e) => value.includes(e));
    } else if (key === 'speed') {
      if (Object.keys(SPEEDS).includes(value)) all.speed = value;
    } else if (typeof value === 'boolean' && typeof all[key] === 'boolean') all[key] = value;
    else if (Number.isFinite(value) && typeof all[key] === 'number') all[key] = limited(key, value);
  });
  return all;
}
function read() {
  try {
    return merged(JSON.parse(localStorage.getItem(PLACE) || '{}'));
  } catch {
    return fresh();
  }
}
export const settings = reactive(read());
export const settingsOpen = ref(false);
export const resetSettings = () => Object.assign(settings, fresh());
watch(settings, () => {
  try {
    localStorage.setItem(PLACE, JSON.stringify(settings));
  } catch {
    // They hold until the page is closed.
  }
});

/** The words on an object, in the order of the settings. A checkbox is written as its name when it is on. */
export function textOf({ id, name, note, size }: { id?: string | number; name?: string; note?: Note; size?: string }) {
  const words = (): string[] => {
    const { definitions, fixed, values } = note!;
    const all = { ...fill(definitions, fixed, false), ...fill(definitions, values, true) };
    return definitions.filter((e) => e.active).map((e) => (e.type === 'checkbox' ? (all[e.key] ? e.name : '') : `${all[e.key] ?? ''}`.trim()));
  };
  const parts = { id: id ? `#${id}` : '', class: name || '', attributes: note && settings.text.includes('attributes') ? words().filter(Boolean).join(', ') : '', size: size || '' };
  return settings.text.map((key) => parts[key]).filter(Boolean).join('  ');
}
