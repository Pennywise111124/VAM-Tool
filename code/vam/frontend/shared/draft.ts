import { watch } from 'vue';
import type { Ref } from 'vue';

/** Keeps text that was not sent yet for this browser tab, because going to another camera loads the page again. */
export function keepDraft(name: string, value: Ref<any>) {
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
