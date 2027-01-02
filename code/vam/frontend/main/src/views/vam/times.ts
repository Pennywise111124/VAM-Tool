/** Names of the kinds of label. A 2D task holds several of them. */
export const LABEL_KINDS: Record<string, string> = {
  box2d: 'Box', polygon2d: 'Polygon', polyline2d: 'Line', points2d: 'Points', ellipse2d: 'Ellipse', cuboid2d: 'Cuboid on image', tag2d: 'Tag',
  mask2d: 'Mask', box3d: '3D box', points3d: '3D points', lane: 'Lane', boundary: 'Boundary',
};
const SOURCES: Record<string, string> = { manual: 'Manual', ai: 'AI', ai_edited: 'AI edited' };
/** Packages from other tools may name their own source. */
export function sourceName(source: string) {
  return SOURCES[source] || 'Imported: ' + source;
}
/** Time in words. Without a measurement it says so, never 0. */
export function duration(ms: number | null) {
  if (ms == null) return 'Not measured';
  const tenths = Math.round(ms / 100);
  if (tenths < 600) return tenths / 10 + ' s';
  const seconds = Math.round(ms / 1000);
  const parts = [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60, seconds % 60];
  return ['h', 'min', 's'].map((unit, i) => (parts[i] ? parts[i] + ' ' + unit : '')).filter(Boolean).join(' ');
}
/** Time on deleted labels, with the ones that were not timed. */
export function discardedTime(d: { unmeasured: number; total_ms: number | null }) {
  if (d.total_ms == null) return 'not measured';
  return duration(d.total_ms) + ' of measured work' + (d.unmeasured ? ', ' + d.unmeasured + ' not measured' : '');
}
