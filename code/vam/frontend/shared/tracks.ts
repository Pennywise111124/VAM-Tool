/** Which frames an object has. Shared by the rules for merging, splitting and copying in both tools. */
export interface TrackItem {
  /** Kind of the label. An object may have one shape of each kind on a frame. */
  kind: string;
  frame: number;
  outside?: boolean;
  /** Worked out by the server from the key frames around it. Nobody drew it, so it is in nobody's way. */
  computed?: boolean;
}

/** Two marks "out of the scene" say the same, so only shapes on one frame are in each other's way. */
export function clashes(a: TrackItem[], b: TrackItem[]) {
  const shown = new Set(a.filter((e) => !e.outside && !e.computed).map((e) => `${e.kind}|${e.frame}`));
  const both = b.filter((e) => !e.outside && !e.computed && shown.has(`${e.kind}|${e.frame}`));
  return [...new Set(both.map((e) => e.frame))].sort((x, y) => x - y);
}
/** Why b cannot become a part of a, or an empty text */
export function mergeProblem(a: TrackItem[], b: TrackItem[]) {
  if (!a.length || !b.length) return 'Select two objects';
  const frames = clashes(a, b);
  if (frames.length) return `Both objects have a shape on frames ${frames.join(', ')}`;
  return '';
}
/** On a frame where one of the two is computed or out of the scene, that one goes and the drawn shape stays. */
export function redundant<T extends TrackItem>(a: T[], b: T[]): T[] {
  const key = (e: T) => `${e.kind}|${e.frame}`;
  const first = new Map(a.map((e) => [key(e), e]));
  return b
    .filter((e) => first.has(key(e)))
    .map((e) => {
      const own = first.get(key(e)) as T;
      return e.computed || (e.outside && !own.computed) ? e : own;
    });
}
/**
 * Frames that show the object again once the mark "out of the scene" at a frame is gone from its track.
 * They were empty before, so they have to be taken out as well when the track ends there.
 */
export function uncovered(own: { frame: number; outside?: boolean }[], kept: { frame: number; outside?: boolean }[], frame: number, all: number[]) {
  if (!own.find((e) => e.frame === frame)?.outside) return [];
  const last = kept.filter((e) => e.frame < frame).sort((a, b) => b.frame - a.frame)[0];
  if (!last || last.outside) return [];
  const next = Math.min(...[...own, ...kept].map((e) => e.frame).filter((e) => e > frame));
  return all.filter((e) => e > frame && e < next);
}
export function splitProblem(items: TrackItem[], frame: number) {
  if (!items.length) return 'Select an object';
  if (!items.some((e) => e.frame < frame)) return 'The object starts on this frame, so it cannot be split here';
  for (const kind of new Set(items.map((e) => e.kind))) {
    const own = items.filter((e) => e.kind === kind);
    for (const part of [own.filter((e) => e.frame < frame), own.filter((e) => e.frame >= frame)]) {
      if (part.length && part.every((e) => e.outside)) return 'Each part needs at least one frame in the scene';
    }
  }
  return '';
}
/** The question before objects are deleted. A track goes as a whole, since Outside is for the frames where it is not seen. */
export function deletion(objects: { name: string; className: string; frames: number; single: boolean; tag?: boolean }[]) {
  const tracks = objects.filter((e) => !e.single).length;
  const [one] = objects;
  const what = tracks ? 'track' : 'shape';
  if (objects.every((e) => e.tag)) {
    const name = objects.length > 1 ? `${objects.length} frame tags` : `the frame tag ${one.className}`;
    return { title: `Delete ${name}?`, subTitle: 'Only this frame changes. You can undo with Ctrl+Z.', okText: 'Delete', cancelText: 'Cancel', okDanger: true };
  }
  const title = objects.length > 1 ? `Delete ${objects.length} objects?` : `Delete ${what} ${[one.className, '#' + one.name].filter(Boolean).join(' ')}?`;
  const where = !tracks ? 'Only this frame changes.'
    : objects.length > 1 ? `${tracks === objects.length ? 'Tracks are' : `${tracks} of them are tracks and are`} deleted on every frame.`
    : `It is deleted on every frame (${one.frames}).`;
  const hint = tracks ? ' If it is only out of sight on some frames, use Outside instead.' : '';
  return { title, subTitle: `${where}${hint} You can undo with Ctrl+Z.`, okText: 'Delete', cancelText: 'Cancel', okDanger: true };
}
/** Tools that speak of other frames. A shape drawn for one frame has none. */
export const FOLLOWING = ['split', 'outside', 'keyframe', 'attach'];
export const ONE_FRAME = 'A single-frame shape does not continue to other frames. Click “Convert to track” in the right panel first';

/** Why the key frame cannot give way to a computed box, or a computed box cannot become a key frame */
export function keyframeProblem(items: TrackItem[], kind: string, frame: number) {
  const own = items.filter((e) => e.kind === kind).sort((a, b) => a.frame - b.frame);
  const now = own.find((e) => e.frame === frame);
  if (!now) return 'Select a box';
  if (now.outside) return 'The object is outside the scene on this frame';
  if (now.computed) return '';
  const keys = own.filter((e) => !e.computed);
  const at = keys.indexOf(now);
  return at > 0 && !keys[at - 1].outside ? '' : 'The first keyframe of a track cannot be removed';
}
/** Why the object cannot be marked out of the scene on this frame */
export function outsideProblem(items: TrackItem[], kind: string, frame: number) {
  const left = items.some((e) => e.kind === kind && e.frame !== frame && !e.outside && !e.computed);
  return left ? '' : 'This is the only keyframe of the object in the scene. Set a keyframe on another frame first, or delete the object';
}
