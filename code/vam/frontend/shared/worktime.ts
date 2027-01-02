/** Hands that rest longer than this are a pause, and none of it counts */
export const PAUSE = 5000;
const INPUTS = ['pointermove', 'pointerdown', 'pointerup', 'wheel', 'keydown', 'keyup'];
/** What a person does on purpose. Pointers also move over a window that is not in front. */
const DELIBERATE = ['pointerdown', 'keydown'];

/**
 * Measures how long a person works on each label, for active_ms in docs/07_AI_QC/16_Tu_dong_hoa.md.
 * The time since the last change goes to what the next change touches, in equal parts when it touches several.
 * Pauses, other tabs and other windows do not count. A label that was never touched has no time, which is not the same as 0.
 */
export class WorkClock<K> {
  private last?: number;
  private away = false;
  /** Time that belongs to no label yet */
  private pending = 0;
  private touched = new Set<() => K | undefined>();
  private named = new Map<K, number>();
  /** Times of labels that are objects. A mask that was thrown away must not stay in memory for its time. */
  private items = new WeakMap<any, number>();
  private quiet = false;

  /** @param working false while the time does not count, for example in view mode */
  constructor(private working: () => boolean, private now = () => performance.now()) {}

  start(): () => void {
    this.away = !document.hasFocus();
    const input = (e: Event) => this.input(DELIBERATE.includes(e.type));
    const leave = (e: Event) => (e.type !== 'blur' || e.target === window) && (e.type === 'blur' || document.hidden) && this.leave();
    const back = (e: Event) => e.target === window && (this.away = false);
    const options = { capture: true, passive: true };
    INPUTS.forEach((e) => window.addEventListener(e, input, options));
    window.addEventListener('blur', leave, true);
    document.addEventListener('visibilitychange', leave, true);
    window.addEventListener('focus', back, true);
    return () => {
      INPUTS.forEach((e) => window.removeEventListener(e, input, true));
      window.removeEventListener('blur', leave, true);
      document.removeEventListener('visibilitychange', leave, true);
      window.removeEventListener('focus', back, true);
    };
  }
  input(deliberate = true) {
    if (deliberate) this.away = false;
    // What changed since the last input was changed by that input.
    this.settle();
    if (this.away || !this.working()) {
      this.last = undefined;
      return;
    }
    const now = this.now();
    const gap = this.last === undefined ? 0 : now - this.last;
    if (gap > 0 && gap <= PAUSE) this.pending += gap;
    this.last = now;
  }
  leave() {
    if (!this.away) this.input(false);
    this.away = true;
    this.last = undefined;
  }

  /** Nobody can work until the next input, for example while a save is on its way. */
  rest() {
    if (!this.away) this.input(false);
    this.last = undefined;
  }
  private timesOf(label: K): Pick<Map<K, number>, 'get' | 'set' | 'delete'> {
    return typeof label === 'object' ? this.items : this.named;
  }

  /** A person changed this. The label is asked for later, because a new shape gets its name while it is added. */
  touch(...labels: (() => K | undefined)[]) {
    if (!this.quiet) labels.forEach((e) => this.touched.add(e));
  }
  /** Runs changes that come from the server and not from the person */
  ignore(change: () => void) {
    const { quiet } = this;
    this.quiet = true;
    try {
      change();
    } finally {
      this.quiet = quiet;
    }
  }
  private settle() {
    if (!this.touched.size) return;
    const labels = new Set([...this.touched].map((e) => e()).filter((e): e is K => e !== undefined));
    this.touched.clear();
    if (!labels.size) return;
    labels.forEach((e) => this.timesOf(e).set(e, (this.timesOf(e).get(e) || 0) + this.pending / labels.size));
    this.pending = 0;
  }
  /** Whole milliseconds that were not sent yet, undefined when nothing was measured */
  spent(label: K): number | undefined {
    this.settle();
    const time = this.timesOf(label).get(label);
    return time === undefined ? undefined : Math.round(time);
  }
  /**
   * Writes the time of each label on its first operation.
   * @return what was written, for sent() once the server has it
   */
  note(ops: any[], labelOf: (op: any) => K | undefined): Map<K, number> {
    const noted = new Map<K, number>();
    ops.forEach((op) => {
      const label = labelOf(op);
      if (label === undefined || noted.has(label)) return;
      const time = this.spent(label);
      if (time === undefined) return;
      op.active_ms = time;
      noted.set(label, time);
    });
    return noted;
  }
  /** The server has these times. What was added since then stays for the next save. Counts once, also when called again. */
  sent(noted: Map<K, number>) {
    noted.forEach((time, label) => {
      const times = this.timesOf(label);
      const rest = (times.get(label) || 0) - time;
      if (rest >= 1) times.set(label, rest);
      else times.delete(label);
    });
    noted.clear();
  }
}
