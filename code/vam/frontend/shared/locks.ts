/** Locked objects can be selected and seen, but nothing changes them. As in CVAT, a lock is not saved with the labels. */
export const LOCKED = 'Unlock the object first';

export class Locks {
  private ids = new Set<string>();
  has(track = '') {
    return this.ids.has(track);
  }
  /** Locks the objects, or unlocks them when all of them are locked */
  set(ids: string[], on = !ids.every((e) => this.ids.has(e))) {
    ids.forEach((e) => (on ? this.ids.add(e) : this.ids.delete(e)));
  }
  /** True when a command would change a locked object. Commands name objects in many ways, so this looks for their tracks. */
  stops(command: string, data: any): boolean {
    return !!this.ids.size && /^(update|delete)-/.test(command) && this.touches(data, 4);
  }
  private touches(data: any, depth: number): boolean {
    if (!data || typeof data !== 'object' || !depth) return false;
    if (Array.isArray(data)) return data.some((e) => this.touches(e, depth));
    const track = data.userData ? data.userData.trackId : data.trackId;
    if (typeof track === 'string') return this.ids.has(track);
    return !data.userData && ['object', 'objects', 'tracks'].some((e) => this.touches(data[e], depth - 1));
  }
}
