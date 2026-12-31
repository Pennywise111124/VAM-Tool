import { reactive, watch } from 'vue';

const PLACE = 'vam-settings';
/** Settings that every labeling page shares, with their usual values */
export const USUAL = { autosave: true, minutes: 1 };
const LIMITS: Record<string, [number, number]> = { minutes: [1, 60] };

/** Takes over what was saved, but only values that make sense. */
export function merged(saved: any): typeof USUAL {
  const all: any = { ...USUAL };
  Object.keys(USUAL).forEach((key) => {
    const value = saved?.[key];
    if (typeof value !== typeof all[key]) return;
    if (typeof value !== 'number') all[key] = value;
    else if (Number.isFinite(value)) {
      const [low, high] = LIMITS[key];
      all[key] = Math.min(high, Math.max(low, Math.round(value)));
    }
  });
  return all;
}
function read() {
  try {
    return merged(JSON.parse(localStorage.getItem(PLACE) || '{}'));
  } catch {
    return { ...USUAL };
  }
}
export const settings = reactive(read());
watch(settings, () => {
  try {
    localStorage.setItem(PLACE, JSON.stringify(settings));
  } catch {
    // They hold until the page is closed.
  }
});
