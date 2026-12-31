import { ref } from 'vue';
import { settings } from './settings';

export interface AutosaveWork {
  /** There is something to save, and this person may save it */
  changed(): boolean;
  /** A shape is being drawn, another save is running or a question is open */
  busy(): boolean;
  /** Why only the person can save this, or an empty text */
  held(): string;
  save(): Promise<unknown>;
  tell(message: string): void;
}
/** Text typed into an attribute counts from the moment the field is left. After this long the typing is taken as finished. */
const TYPING = 30000;
const RETRY = 15000;
/** The frames are being played */
export const playing = ref(false);

/**
 * Saves by itself, so that no change stays unsaved for longer than the time in the settings.
 * It never saves in the middle of a stroke, a drag or a word. The page saves in its usual way, with the lock and the version check.
 */
export function startAutosave(work: AutosaveWork): () => void {
  let since = 0, pressed = false, told = '';
  let field: HTMLElement | undefined, typed = 0, composing = false;

  const down = () => (pressed = true);
  const up = () => (pressed = false);
  const input = (e: Event) => {
    const target = e.target as HTMLElement;
    if (!target.closest?.('[data-attr]') || !target.matches('textarea,input[type=number]')) return;
    field = target;
    typed = Date.now();
    composing = !!(e as InputEvent).isComposing;
  };
  /** Some browsers send no input event after the last letter is put together. */
  const composed = (e: Event) => {
    composing = false;
    if (e.target === field) typed = Date.now();
  };
  const left = (e: Event) => {
    if (e.target === field) field = undefined;
  };
  const tick = async () => {
    const now = Date.now();
    if (field && !field.isConnected) field = undefined;
    if (field && settings.autosave && !composing && now - typed >= TYPING) field.dispatchEvent(new Event('change', { bubbles: true }));
    if (!settings.autosave || !work.changed()) {
      since = 0;
      told = '';
      return;
    }
    since = since || now;
    if (now - since < settings.minutes * 60000 || pressed || field || playing.value || work.busy()) return;
    const held = work.held();
    if (held) {
      if (held !== told) work.tell(held);
      told = held;
      // Asked again after a while, because comparing all frames takes time.
      since = now - settings.minutes * 60000 + RETRY;
      return;
    }
    // Counted from here again, so a save that fails is not repeated every second.
    since = now;
    told = '';
    await work.save();
  };

  const listeners: [string, (e: any) => void][] = [
    ['pointerdown', down], ['pointerup', up], ['pointercancel', up], ['blur', up], ['input', input], ['compositionend', composed], ['change', left],
  ];
  // A blur of the window ends a drag, a blur of a field does not bubble but is seen while capturing, so only the window counts.
  const run = listeners.map(([name, act]) => [name, (e: any) => (name !== 'blur' || e.target === window) && act(e)] as const);
  run.forEach(([name, act]) => window.addEventListener(name, act, true));
  const timer = window.setInterval(tick, 1000);
  return () => {
    window.clearInterval(timer);
    run.forEach(([name, act]) => window.removeEventListener(name, act, true));
  };
}
