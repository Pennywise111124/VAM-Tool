/** Kinds of tasks with labels on an image. */
export const GRID_KINDS = ['box2d', 'mask2d'];

export function taskIds(query: unknown) {
  if (typeof query !== 'string' || !query.trim()) throw new Error('Choose tasks first. Use ?tasks=12,13.');
  const ids = query.split(',').map(value => {
    const id = Number(value);
    if (!/^\d+$/.test(value.trim()) || !Number.isSafeInteger(id) || id < 1)
      throw new Error('Use positive task numbers separated by commas.');
    return id;
  });
  const unique = [...new Set(ids)];
  if (unique.length > 20) throw new Error('Choose up to 20 tasks.');
  return unique;
}

export type Bounds = { left: number; top: number; right: number; bottom: number };
export const area = (b: Bounds) => (b.right - b.left) * (b.bottom - b.top);

export function bounds(kind: string, k: any): Bounds | undefined {
  if (kind === 'box2d' || kind === 'ellipse2d') {
    const angle = (k.rotation || 0) * Math.PI / 180;
    const c = Math.abs(Math.cos(angle)), s = Math.abs(Math.sin(angle));
    const box = kind === 'box2d';
    const x = box ? k.x + k.w / 2 : k.cx, y = box ? k.y + k.h / 2 : k.cy;
    const dx = box ? (k.w * c + k.h * s) / 2 : Math.hypot(k.rx * c, k.ry * s);
    const dy = box ? (k.w * s + k.h * c) / 2 : Math.hypot(k.rx * s, k.ry * c);
    return { left: x - dx, top: y - dy, right: x + dx, bottom: y + dy };
  }
  if (!k.points?.length) return;
  let left = Infinity, top = Infinity, right = -Infinity, bottom = -Infinity;
  for (const [x, y] of k.points) {
    left = Math.min(left, x);
    top = Math.min(top, y);
    right = Math.max(right, x);
    bottom = Math.max(bottom, y);
  }
  return { left, top, right, bottom };
}

export function bestFrame(label: any) {
  const { data, kind } = label;
  const excluded = new Set(data.excluded_frames);
  if (kind === 'tag2d') return;
  if (kind === 'mask2d' && !excluded.has(data.frame)) return { frame: data.frame as number, box: undefined };
  let best: { frame: number; box: Bounds; hidden: boolean } | undefined;
  for (const k of data.keyframes || []) {
    if (k.outside || excluded.has(k.frame)) continue;
    const box = bounds(kind, k);
    if (!box || !Number.isFinite(area(box))) continue;
    const hidden = !!k.occluded;
    if (!best || (hidden !== best.hidden ? !hidden : area(box) > area(best.box)))
      best = { frame: k.frame, box, hidden };
  }
  return best;
}

// The mask is grey. Its last painted pixel belongs inside the crop.
export function maskBounds(rgba: Uint8ClampedArray, width: number): Bounds {
  let left = width, right = 0, top = Infinity, bottom = 0;
  for (let i = 0; i < rgba.length; i += 4) {
    if (!rgba[i]) continue;
    const x = i / 4 % width, y = Math.floor(i / 4 / width);
    left = Math.min(left, x);
    top = Math.min(top, y);
    right = Math.max(right, x + 1);
    bottom = y + 1;
  }
  if (!bottom) throw new Error('Empty mask');
  return { left, top, right, bottom };
}

export function crop(b: Bounds, width: number, height: number) {
  const left = Math.max(0, b.left), right = Math.min(width, b.right);
  const top = Math.max(0, b.top), bottom = Math.min(height, b.bottom);
  if (left > right || top > bottom) throw new Error('Outside the image');
  const dx = Math.max(6, (right - left) * 0.15), dy = Math.max(6, (bottom - top) * 0.15);
  const x = Math.max(0, Math.floor(left - dx)), y = Math.max(0, Math.floor(top - dy));
  const w = Math.min(width, Math.ceil(right + dx)) - x;
  const h = Math.min(height, Math.ceil(bottom + dy)) - y;
  return { x, y, w, h, left: left - x, top: top - y, right: right - x, bottom: bottom - y };
}
