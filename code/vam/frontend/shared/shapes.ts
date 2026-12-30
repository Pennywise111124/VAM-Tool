/**
 * Shapes of a 2D task, between the server's key frames and the attributes of the drawing.
 * Nothing here knows the editor, so all of it can be tested on its own.
 */
export const IMAGE_KINDS = {
  box2d: { shape: 'rect', name: 'Box' },
  polygon2d: { shape: 'polygon', name: 'Polygon' },
  polyline2d: { shape: 'polyline', name: 'Polyline' },
  points2d: { shape: 'points', name: 'Points' },
  ellipse2d: { shape: 'ellipse', name: 'Ellipse' },
  cuboid2d: { shape: 'cuboid', name: 'Cuboid' },
  tag2d: { shape: 'tag', name: 'Tag' },
} as const;
export type ImageKind = keyof typeof IMAGE_KINDS;

export interface Point {
  x: number;
  y: number;
}
export interface Size {
  width: number;
  height: number;
}
/** What Konva keeps for a shape. A turned box is turned around x, y, its first corner. */
export interface Attrs {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  rotation?: number;
  points?: Point[];
  innerPoints?: { points: Point[] }[];
}
export interface Geometry {
  x?: number;
  y?: number;
  w?: number;
  h?: number;
  cx?: number;
  cy?: number;
  rx?: number;
  ry?: number;
  rotation?: number;
  points?: number[][];
  holes?: number[][][];
}
export interface Keyframe extends Geometry {
  frame: number;
  occluded: boolean;
  outside: boolean;
  /** Attributes that may differ between frames */
  attributes?: Record<string, any>;
  /** Drawing order, larger is in front */
  z?: number;
}

/** Smaller differences come from drawing and are not a change, in pixels or degrees */
const SAME = 0.005;
const MAX_POINTS = 5000;

export function kindOf(shape: string): ImageKind | undefined {
  // The original tool draws a single point with a shape of its own.
  if (shape === 'key-point') return 'points2d';
  return (Object.keys(IMAGE_KINDS) as ImageKind[]).find((e) => IMAGE_KINDS[e].shape === shape);
}

function turn(x: number, y: number, degrees: number): Point {
  const angle = (degrees * Math.PI) / 180;
  const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
  return { x: x * cos - y * sin, y: x * sin + y * cos };
}
const plain = (points: number[][]) => points.map(([x, y]) => ({ x, y }));

export function toAttrs(kind: ImageKind, e: Geometry): Attrs {
  if (kind === 'tag2d') return {};
  if (e.points) {
    const attrs: Attrs = { x: 0, y: 0, points: plain(e.points) };
    if (kind === 'polygon2d') attrs.innerPoints = (e.holes || []).map((hole) => ({ points: plain(hole) }));
    return attrs;
  }
  const isBox = kind === 'box2d';
  const width = isBox ? (e.w as number) : (e.rx as number) * 2;
  const height = isBox ? (e.h as number) : (e.ry as number) * 2;
  const rotation = e.rotation || 0;
  if (isBox && !rotation) return { x: e.x, y: e.y, width, height, rotation };
  const cx = isBox ? (e.x as number) + width / 2 : (e.cx as number);
  const cy = isBox ? (e.y as number) + height / 2 : (e.cy as number);
  const corner = turn(-width / 2, -height / 2, rotation);
  return { x: cx + corner.x, y: cy + corner.y, width, height, rotation };
}

/** The geometry as it is drawn, not yet rounded or cut at the edge of the image. */
export function measure(kind: ImageKind, attrs: Attrs): Geometry {
  const { x = 0, y = 0 } = attrs;
  if (kind === 'tag2d') return {};
  if (kind !== 'box2d' && kind !== 'ellipse2d') {
    // The original tool draws one point without a list of points.
    const move = (e: Point) => [e.x + x, e.y + y];
    const points = (attrs.points?.length ? attrs.points : [{ x: 0, y: 0 }]).map(move);
    if (kind !== 'polygon2d') return { points };
    return { points, holes: (attrs.innerPoints || []).map((e) => e.points.map(move)) };
  }
  const width = attrs.width || 0;
  const height = attrs.height || 0;
  const rotation = (((attrs.rotation || 0) % 360) + 360) % 360;
  const middle = turn(width / 2, height / 2, rotation);
  const [cx, cy, w, h] = [x + middle.x, y + middle.y, Math.abs(width), Math.abs(height)];
  if (kind === 'ellipse2d') return { cx, cy, rx: w / 2, ry: h / 2, rotation };
  return { x: cx - w / 2, y: cy - h / 2, w, h, rotation };
}

const round = (value: number) => Math.round(value * 100) / 100;
const turned = (e: Geometry) => Math.min(e.rotation || 0, 360 - (e.rotation || 0)) > SAME;

function sameRing(a: number[][], b: number[][]) {
  return a.length === b.length && a.every((p, i) => p.every((e, axis) => Math.abs(e - b[i][axis]) < SAME));
}
export function sameGeometry(a: Geometry, b: Geometry): boolean {
  const difference = Math.abs((a.rotation || 0) - (b.rotation || 0));
  if (Math.min(difference, 360 - difference) >= SAME) return false;
  const sides = ['x', 'y', 'w', 'h', 'cx', 'cy', 'rx', 'ry'] as const;
  if (sides.some((e) => Math.abs((a[e] ?? 0) - (b[e] ?? 0)) >= SAME)) return false;
  const holes = [a.holes || [], b.holes || []];
  return (
    sameRing(a.points || [], b.points || []) &&
    holes[0].length === holes[1].length &&
    holes[0].every((e, i) => sameRing(e, holes[1][i]))
  );
}

/** Leaves out the corners that lie less than a tolerance from the line through the others (Douglas and Peucker). */
export function simplified(points: number[][], tolerance: number, closed: boolean): number[][] {
  const away = ([x, y]: number[], [ax, ay]: number[], [bx, by]: number[]) => {
    const [dx, dy] = [bx - ax, by - ay];
    const part = dx || dy ? Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))) : 0;
    return Math.hypot(x - ax - part * dx, y - ay - part * dy);
  };
  const thin = (line: number[][]): number[][] => {
    let [far, at] = [0, 0];
    for (let i = 1; i < line.length - 1; i++) {
      const distance = away(line[i], line[0], line[line.length - 1]);
      if (distance > far) [far, at] = [distance, i];
    }
    if (far <= tolerance) return line.length > 1 ? [line[0], line[line.length - 1]] : line;
    return [...thin(line.slice(0, at + 1)).slice(0, -1), ...thin(line.slice(at))];
  };
  if (!closed) return thin(points);
  // A ring is two lines, between its first corner and the one farthest from it.
  const distances = points.map((p) => Math.hypot(p[0] - points[0][0], p[1] - points[0][1]));
  const half = distances.indexOf(Math.max(...distances));
  return [...thin(points.slice(0, half + 1)).slice(0, -1), ...thin([...points.slice(half), points[0]]).slice(0, -1)];
}
export function areaOf(ring: number[][]) {
  return Math.abs(ring.reduce((sum, [x, y], i) => {
    const [nextX, nextY] = ring[(i + 1) % ring.length];
    return sum + x * nextY - nextX * y;
  }, 0) / 2);
}

/** Rounds and checks a drawing by the rules of the server, so a refusal is known before the save. */
function settle(kind: ImageKind, e: Geometry, image: Size): Geometry {
  const clamp = (value: number, max: number) => round(Math.min(Math.max(value, 0), max));
  const requireInside = (x: number, y: number) => {
    if (x < 0 || y < 0 || x > image.width || y > image.height) throw new Error('is outside the image');
  };
  if (kind === 'tag2d') return {};
  if (e.points) {
    const isCuboid = kind === 'cuboid2d';
    const tidy = (ring: number[][], closed: boolean) => {
      const fresh = isCuboid
        ? ring.map((p) => p.map(round))
        : ring.map(([x, y]) => [clamp(x, image.width), clamp(y, image.height)]);
      const equal = (a: number[], b: number[]) => a[0] === b[0] && a[1] === b[1];
      if (closed && fresh.length > 1 && equal(fresh[0], fresh[fresh.length - 1])) fresh.pop();
      if (fresh.length > MAX_POINTS) throw new Error(`has more than ${MAX_POINTS} points`);
      return fresh;
    };
    const points = tidy(e.points, kind === 'polygon2d');
    const different = new Set(points.map(String)).size;
    if (isCuboid) {
      if (different !== 8) throw new Error('needs 8 different corners');
      const middle = (axis: number) => points.reduce((sum, p) => sum + p[axis], 0) / 8;
      requireInside(middle(0), middle(1));
      return { points };
    }
    if (kind === 'polyline2d' && different < 2) throw new Error('needs at least 2 different points');
    if (kind !== 'polygon2d') return { points };
    const holes = (e.holes || []).map((hole) => tidy(hole, true));
    [points, ...holes].forEach((ring) => {
      if (new Set(ring.map(String)).size < 3 || areaOf(ring) < 0.01) throw new Error('has a ring without enough area');
    });
    return holes.length ? { points, holes } : { points };
  }
  const rotation = turned(e) ? round(e.rotation as number) % 360 : 0;
  const extra = rotation ? { rotation } : {};
  if (kind === 'ellipse2d') {
    const [cx, cy, rx, ry] = [e.cx, e.cy, e.rx, e.ry].map((value) => round(value as number));
    if (rx <= 0 || ry <= 0) throw new Error('is too small');
    requireInside(cx, cy);
    return { cx, cy, rx, ry, ...extra };
  }
  const [x, y, w, h] = [e.x, e.y, e.w, e.h].map((value) => value as number);
  if (rotation) {
    if (round(w) <= 0 || round(h) <= 0) throw new Error('is too small');
    requireInside(x + w / 2, y + h / 2);
    return { x: round(x), y: round(y), w: round(w), h: round(h), ...extra };
  }
  const [left, right] = [clamp(x, image.width), clamp(x + w, image.width)];
  const [top, bottom] = [clamp(y, image.height), clamp(y + h, image.height)];
  if (right <= left || bottom <= top) throw new Error('is outside the image');
  return { x: left, y: top, w: round(right - left), h: round(bottom - top) };
}

export interface Flags {
  occluded?: boolean;
  outside?: boolean;
}
/** Gives back the very same key frame when nothing changed, so a save sends only what was edited. */
export function toKeyframe(
  kind: ImageKind,
  attrs: Attrs,
  flags: Flags,
  frame: number,
  image: Size,
  before?: Keyframe,
): Keyframe {
  if (flags.outside) return before?.outside ? before : { frame, occluded: false, outside: true };
  const occluded = !!flags.occluded;
  const drawn = measure(kind, attrs);
  if (before && !before.outside) {
    if (sameGeometry(before, drawn)) return before.occluded === occluded ? before : { ...before, occluded };
    // Rounding both edges can move a side by more than half a hundredth of a pixel.
    const settled = settle(kind, drawn, image);
    if (sameGeometry(before, settled)) return before.occluded === occluded ? before : { ...before, occluded };
    return { frame, ...settled, occluded, outside: false };
  }
  return { frame, ...settle(kind, drawn, image), occluded, outside: false };
}

/** Geometry for a frame that has none, taken from the closest frame that has one. */
export function nearest<T extends { frame: number; outside: boolean }>(keyframes: T[], frame: number) {
  const distance = (e: T) => Math.abs(e.frame - frame);
  return keyframes.filter((e) => !e.outside).sort((a, b) => distance(a) - distance(b))[0] as T | undefined;
}

export function insideRing(ring: number[][], x: number, y: number) {
  let inside = false;
  ring.forEach(([x1, y1], i) => {
    const [x2, y2] = ring[(i + 1) % ring.length];
    if (y1 > y !== y2 > y && x < ((x2 - x1) * (y - y1)) / (y2 - y1) + x1) inside = !inside;
  });
  return inside;
}
function distanceTo([x1, y1]: number[], [x2, y2]: number[], x: number, y: number) {
  const length = (x2 - x1) ** 2 + (y2 - y1) ** 2;
  const t = length ? Math.max(0, Math.min(1, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / length)) : 0;
  return Math.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1));
}
/** Is (x, y) on the shape? Lines and points are hit within reach pixels. */
export function hits(kind: ImageKind, attrs: Attrs, x: number, y: number, reach = 5): boolean {
  if (kind === 'tag2d') return false;
  const e = measure(kind, attrs);
  if (e.points) {
    const { points, holes = [] } = e;
    if (kind === 'polygon2d') return insideRing(points, x, y) && !holes.some((hole) => insideRing(hole, x, y));
    if (kind === 'cuboid2d') return [points.slice(0, 4), points.slice(4)].some((face) => insideRing(face, x, y));
    if (kind === 'points2d') return points.some((p) => Math.hypot(p[0] - x, p[1] - y) <= reach);
    return points.some((p, i) => i > 0 && distanceTo(points[i - 1], p, x, y) <= reach);
  }
  const isBox = kind === 'box2d';
  const [w, h] = isBox ? [(e.w as number) / 2, (e.h as number) / 2] : [e.rx as number, e.ry as number];
  const [cx, cy] = isBox ? [(e.x as number) + w, (e.y as number) + h] : [e.cx as number, e.cy as number];
  const p = turn(x - cx, y - cy, -(e.rotation || 0));
  if (isBox) return Math.abs(p.x) <= w && Math.abs(p.y) <= h;
  return (p.x / w) ** 2 + (p.y / h) ** 2 <= 1;
}

/** The 8 corners of a new cuboid: the drawn front face, then a back face up and to the right. */
export function cuboidFrom(front: { x: number; y: number; width: number; height: number }): Point[] {
  const { x, y, width, height } = front;
  const depth = Math.min(width, height) * 0.3;
  const face = (dx: number, dy: number) => [
    { x: x + dx, y: y + dy },
    { x: x + dx + width, y: y + dy },
    { x: x + dx + width, y: y + dy + height },
    { x: x + dx, y: y + dy + height },
  ];
  return [...face(0, 0), ...face(depth, -depth)];
}

/**
 * Cuts a polygon along a line that crosses its outline exactly twice.
 * Holes go with the piece they are in. Gives the larger piece first.
 */
export function slicePolygon(points: number[][], holes: number[][][], line: number[][]) {
  const crossings: { at: number; on: number; point: number[] }[] = [];
  const cross = (a: number[], b: number[], c: number[], d: number[]) => {
    const [rx, ry, sx, sy] = [b[0] - a[0], b[1] - a[1], d[0] - c[0], d[1] - c[1]];
    const scale = rx * sy - ry * sx;
    if (!scale) return undefined;
    const t = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / scale;
    const u = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / scale;
    return t >= 0 && t < 1 && u >= 0 && u < 1 ? { t, u, point: [a[0] + t * rx, a[1] + t * ry] } : undefined;
  };
  for (let i = 0; i + 1 < line.length; i++) {
    points.forEach((p, side) => {
      const hit = cross(line[i], line[i + 1], p, points[(side + 1) % points.length]);
      if (hit) crossings.push({ at: i + hit.t, on: side + hit.u, point: hit.point });
    });
    holes.forEach((hole) =>
      hole.forEach((p, side) => {
        if (cross(line[i], line[i + 1], p, hole[(side + 1) % hole.length])) {
          throw new Error('The cut must not cross a hole of the polygon');
        }
      }),
    );
  }
  if (crossings.length !== 2) throw new Error('The cut must cross the edge of the polygon exactly twice');
  const [start, end] = crossings.sort((a, b) => a.at - b.at);
  const inner = line.filter((_, i) => i > start.at && i < end.at);
  /** Outline from one crossing forward to the other */
  const walk = (from: number, to: number) => {
    const count = points.length;
    const last = to > from ? to : to + count;
    const ring: number[][] = [];
    for (let i = Math.floor(from) + 1; i <= last; i++) {
      if (i < last) ring.push(points[i % count]);
    }
    return ring;
  };
  const pieces = [
    [start.point, ...inner, end.point, ...walk(end.on, start.on)],
    [end.point, ...inner.slice().reverse(), start.point, ...walk(start.on, end.on)],
  ].map((ring) => ({
    points: ring,
    holes: holes.filter((hole) => insideRing(ring, hole[0][0], hole[0][1])),
  }));
  if (pieces.some((e) => areaOf(e.points) < 0.01)) throw new Error('The cut only touches the edge of the polygon');
  return pieces.sort((a, b) => areaOf(b.points) - areaOf(a.points));
}
