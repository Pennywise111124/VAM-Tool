/** Two straight lines, each given by its ends, cross or touch */
function meet(a: number[], b: number[], c: number[], d: number[]) {
  const side = (p: number[], q: number[], r: number[]) => Math.sign((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]));
  return side(a, b, c) !== side(a, b, d) && side(c, d, a) !== side(c, d, b);
}

/**
 * A mask as one byte for each pixel, 1 for the object and 0 for the background.
 * Pixel (x, y) covers the square from (x, y) to (x + 1, y + 1). It is painted when its centre is inside the shape.
 */
export class Mask {
  readonly width: number;
  readonly height: number;
  pixels: Uint8Array;

  constructor(width: number, height: number, pixels = new Uint8Array(width * height)) {
    this.width = width;
    this.height = height;
    this.pixels = pixels;
  }
  get empty() {
    return !this.pixels.includes(1);
  }

  /** One dab of a round or square brush. Sizes 1, 2 and 3 are full squares. */
  dab(x: number, y: number, size: number, value: 0 | 1, square = false) {
    const left = Math.round(x - size / 2);
    const top = Math.round(y - size / 2);
    const radius = size / 2;
    for (let j = Math.max(top, 0); j < Math.min(top + size, this.height); j++) {
      for (let i = Math.max(left, 0); i < Math.min(left + size, this.width); i++) {
        const dx = i + 0.5 - left - radius;
        const dy = j + 0.5 - top - radius;
        if (square || dx * dx + dy * dy <= radius * radius) this.pixels[j * this.width + i] = value;
      }
    }
  }
  stroke(from: number[], to: number[], size: number, value: 0 | 1, square = false) {
    const steps = Math.max(1, Math.ceil(Math.hypot(to[0] - from[0], to[1] - from[1]) * 2));
    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      this.dab(from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t, size, value, square);
    }
  }
  /** Even-odd rule, so a polygon that crosses itself leaves its middle open. */
  polygon(points: number[][], value: 0 | 1) {
    for (let y = 0; y < this.height; y++) {
      const crossings: number[] = [];
      points.forEach(([x1, y1], i) => {
        const [x2, y2] = points[(i + 1) % points.length];
        const line = y + 0.5;
        if (y1 <= line !== y2 <= line) crossings.push(x1 + ((line - y1) * (x2 - x1)) / (y2 - y1));
      });
      crossings.sort((a, b) => a - b);
      for (let i = 0; i + 1 < crossings.length; i += 2) {
        const start = Math.max(0, Math.ceil(crossings[i] - 0.5));
        const end = Math.min(this.width, Math.ceil(crossings[i + 1] - 0.5));
        if (end > start) this.pixels.fill(value, y * this.width + start, y * this.width + end);
      }
    }
  }

  add(other: Mask) {
    if (other.width !== this.width || other.height !== this.height) throw new Error('The two masks have different image sizes');
    other.pixels.forEach((e, i) => {
      if (e) this.pixels[i] = 1;
    });
  }
  /**
   * Cuts along a line. This mask keeps the largest piece of every part that falls apart, the rest is given back.
   * A line that passes between parts takes them apart by the side they are on.
   * Pixels under the line go to a neighbour, so none is lost. Gives undefined when nothing falls apart.
   */
  slice(line: number[][]): Mask | undefined {
    const { width, height, pixels } = this;
    const cut = new Mask(width, height);
    // The line is 2 pixels thick, because pieces that touch at a corner count as one.
    line.forEach((p, i) => i > 0 && cut.stroke(line[i - 1], p, 2, 1));
    const whole = parts(this, () => true);
    const pieces = parts(this, (i) => !cut.pixels[i]);
    const biggest = new Map<number, number>();
    const partOf = (piece: number) => whole.label[pieces.first[piece]];
    pieces.size.forEach((size, piece) => {
      const best = biggest.get(partOf(piece));
      if (best === undefined || size > pieces.size[best]) biggest.set(partOf(piece), piece);
    });
    if (pieces.size.length <= biggest.size) {
      // Only the middle of the line counts here, so that it fits through a gap of one pixel.
      const thin = new Mask(width, height);
      line.forEach((p, i) => i > 0 && thin.stroke(line[i - 1], p, 1, 1));
      return pixels.some((e, i) => e && thin.pixels[i]) ? undefined : this.divide(whole, line);
    }
    // Pixels under the line join the piece next to them, step by step.
    const { label } = pieces;
    let waiting: number[] = [];
    pixels.forEach((e, i) => e && label[i] < 0 && waiting.push(i));
    while (waiting.length) {
      const joined: [number, number][] = [];
      const left = waiting.filter((i) => {
        const next = around(i, width, height).find((e) => label[e] >= 0);
        if (next !== undefined) joined.push([i, label[next]]);
        return next === undefined;
      });
      if (!joined.length) break;
      joined.forEach(([i, piece]) => (label[i] = piece));
      waiting = left;
    }
    const rest = new Mask(width, height);
    const own = new Set(biggest.values());
    this.pixels = pixels.slice();
    label.forEach((piece, i) => {
      if (piece < 0 || own.has(piece)) return;
      rest.pixels[i] = 1;
      this.pixels[i] = 0;
    });
    return rest;
  }

  /** Gives back the parts on one side of the line through both ends, the side with fewer pixels. */
  private divide({ label, size }: ReturnType<typeof parts>, line: number[][]): Mask | undefined {
    const [x1, y1] = line[0];
    const [x2, y2] = line[line.length - 1];
    const lean = size.map(() => 0);
    const middle = size.map(() => [0, 0]);
    label.forEach((part, i) => {
      if (part < 0) return;
      const [x, y] = [(i % this.width) + 0.5, Math.floor(i / this.width) + 0.5];
      lean[part] += Math.sign((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1));
      middle[part][0] += x / size[part];
      middle[part][1] += y / size[part];
    });
    const left = lean.map((e) => e > 0);
    // A line drawn beside the parts takes nothing apart, it has to go between two of them.
    const between = middle.some((a, m) => middle.some((b, n) => left[m] && !left[n] && line.some((p, i) => i > 0 && meet(a, b, line[i - 1], p))));
    if (!between) return undefined;
    const sum = (side: boolean) => size.reduce((all, e, part) => all + (left[part] === side ? e : 0), 0);
    if (!sum(true) || !sum(false)) return undefined;
    const goes = sum(true) < sum(false);
    const rest = new Mask(this.width, this.height);
    this.pixels = this.pixels.slice();
    label.forEach((part, i) => {
      if (part < 0 || left[part] !== goes) return;
      rest.pixels[i] = 1;
      this.pixels[i] = 0;
    });
    return rest;
  }

  /** PNG with a single 8-bit grey channel, 255 for the object. A canvas can only write RGBA. */
  async toPng(): Promise<Blob> {
    const { width, height, pixels } = this;
    const rows = new Uint8Array((width + 1) * height);
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        if (pixels[y * width + x]) rows[y * (width + 1) + x + 1] = 255;
      }
    }
    const header = new Uint8Array(13);
    const view = new DataView(header.buffer);
    view.setUint32(0, width);
    view.setUint32(4, height);
    header[8] = 8;
    const Deflate = (globalThis as any).CompressionStream;
    const packed = new Blob([rows]).stream().pipeThrough(new Deflate('deflate'));
    const data = new Uint8Array(await new Response(packed as any).arrayBuffer());
    const start = new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]);
    const parts = [start, chunk('IHDR', header), chunk('IDAT', data), chunk('IEND', new Uint8Array(0))];
    return new Blob(parts, { type: 'image/png' });
  }
  static async fromPng(file: Blob): Promise<Mask> {
    const picture = await createImageBitmap(file);
    const { width, height } = picture;
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext('2d') as CanvasRenderingContext2D;
    context.drawImage(picture, 0, 0);
    const { data } = context.getImageData(0, 0, width, height);
    const mask = new Mask(width, height);
    for (let i = 0; i < mask.pixels.length; i++) mask.pixels[i] = data[i * 4] > 0 ? 1 : 0;
    return mask;
  }
}

function around(i: number, width: number, height: number) {
  const x = i % width;
  const near: number[] = [];
  if (x > 0) near.push(i - 1);
  if (x + 1 < width) near.push(i + 1);
  if (i >= width) near.push(i - width);
  if (i + width < width * height) near.push(i + width);
  return near;
}
/** Connected parts of a mask, -1 where there is none */
function parts({ width, height, pixels }: Mask, open: (i: number) => boolean) {
  const label = new Int32Array(pixels.length).fill(-1);
  const size: number[] = [];
  const first: number[] = [];
  for (let start = 0; start < pixels.length; start++) {
    if (!pixels[start] || label[start] >= 0 || !open(start)) continue;
    const part = size.length;
    const queue = [start];
    label[start] = part;
    let count = 0;
    while (queue.length) {
      const i = queue.pop() as number;
      count++;
      for (const next of around(i, width, height)) {
        if (pixels[next] && label[next] < 0 && open(next)) {
          label[next] = part;
          queue.push(next);
        }
      }
    }
    size.push(count);
    first.push(start);
  }
  return { label, size, first };
}

function chunk(name: string, data: Uint8Array) {
  const bytes = new Uint8Array(data.length + 12);
  const view = new DataView(bytes.buffer);
  view.setUint32(0, data.length);
  for (let i = 0; i < 4; i++) bytes[4 + i] = name.charCodeAt(i);
  bytes.set(data, 8);
  let crc = 0xffffffff;
  for (let i = 4; i < data.length + 8; i++) {
    crc ^= bytes[i];
    for (let bit = 0; bit < 8; bit++) crc = crc & 1 ? (crc >>> 1) ^ 0xedb88320 : crc >>> 1;
  }
  view.setUint32(data.length + 8, ~crc >>> 0);
  return bytes;
}

/** True when two sides of a closed polygon cross. Sides that only touch are fine. */
export function crosses(points: number[][]) {
  const turn = (a: number[], b: number[], c: number[]) => Math.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]));
  const sides = points.map((e, i) => [e, points[(i + 1) % points.length]]);
  return sides.some(([a, b], i) =>
    sides.slice(i + 1).some(([c, d]) => turn(a, b, c) * turn(a, b, d) < 0 && turn(c, d, a) * turn(c, d, b) < 0));
}
