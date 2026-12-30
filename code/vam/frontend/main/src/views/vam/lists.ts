import { computed, ref, watch } from 'vue';
import type { Ref } from 'vue';

export const PRIORITIES: Record<string, string> = { high: 'High', normal: 'Normal', low: 'Low' };

/** Keeps filters for this browser tab, so that a list looks the same after a task was opened. Call it before watching the values. */
export function kept(name: string, state: Record<string, Ref<any>>) {
  try {
    const saved = JSON.parse(sessionStorage.getItem(name) || '{}');
    for (const key of Object.keys(state)) if (typeof saved[key] === typeof state[key].value) state[key].value = saved[key];
  } catch { /* the filters start empty */ }
  watch(Object.values(state), () => {
    try {
      sessionStorage.setItem(name, JSON.stringify(Object.fromEntries(Object.entries(state).map(([key, value]) => [key, value.value]))));
    } catch { /* they are lost on the next page, nothing else is */ }
  });
}

export const PAGE = 20;
export function usePages(items: Ref<any[]>) {
  const wanted = ref(1);
  const pages = computed(() => Math.max(1, Math.ceil(items.value.length / PAGE)));
  // A refresh may leave fewer pages than before.
  const page = computed(() => Math.min(wanted.value, pages.value));
  const shown = computed(() => items.value.slice((page.value - 1) * PAGE, page.value * PAGE));
  const range = computed(() => (pages.value > 1 ? (page.value - 1) * PAGE + 1 + '–' + ((page.value - 1) * PAGE + shown.value.length) + ' of ' : '') + items.value.length);
  return { wanted, pages, page, shown, range };
}

/** Accents and case do not matter in a search. */
export const norm = (s: string) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
export const found = (query: string, ...texts: any[]) => norm(texts.join(' ')).includes(norm(query.trim()));

/** The due date in words. It is a calendar date, so the clock and the time zone of the server do not matter. */
export function dueOf(t: any, now = new Date()) {
  if (!t.due_on || ['accepted', 'cancelled'].includes(t.state)) return null;
  const [y, m, d] = t.due_on.split('-').map(Number);
  const days = Math.round((Date.UTC(y, m - 1, d) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 86400000);
  const text = days < -1 ? `${-days} days late` : days === -1 ? '1 day late' : days === 0 ? 'Due today' : days === 1 ? 'Due tomorrow'
    : `Due ${String(d).padStart(2, '0')}/${String(m).padStart(2, '0')}/${y}`;
  return { text, level: days < 0 ? 'late' : days <= 1 ? 'soon' : 'later' };
}

/** The due date for a column already headed Due. */
export function dueShort(t: any, now = new Date()) {
  const text = (dueOf(t, now)?.text || '–').replace('Due ', '');
  return text[0].toUpperCase() + text.slice(1);
}

/** Frames with something drawn or changed. Interpolation fills the frames between, so all of them are not always needed. */
export function progressText(t: any) {
  const p = t.progress;
  if (!p) return '';
  if (!p.edited_frames) return 'Not started';
  return `${p.edited_frames} / ${t.last_idx - t.first_idx + 1} frames edited · ${p.objects} ${p.objects === 1 ? 'object' : 'objects'}`;
}
export const PROGRESS_HELP = 'Frames where something was drawn or changed. Frames filled by interpolation are not counted.';
