import { watch } from 'vue';
import type { Ref } from 'vue';
import { vamUser } from './vam';

/**
 * Keeps text that was not sent yet for this browser tab, because going to another camera loads the page again.
 * Each person has their own, because the next one may sign in on the same tab.
 */
export function keepDraft(task: string, value: Ref<any>) {
  const user = vamUser();
  if (!user) return;
  const name = `${task}-${user}`;
  try {
    const saved = JSON.parse(sessionStorage.getItem(name) || 'null');
    if (saved) value.value = saved;
  } catch { /* the draft starts empty */ }
  watch(value, (now) => {
    try {
      sessionStorage.setItem(name, JSON.stringify(now));
    } catch { /* it is lost on the next page, nothing else is */ }
  }, { deep: true });
}
