/** Colors that tell the objects of a frame apart. Neighbouring numbers get hues that are far from each other. */
export function objectColor(number: number): string {
  const hue = (number * 137.508 + 20) % 360;
  const part = (shift: number) => {
    const k = (shift + hue / 30) % 12;
    const value = 0.62 - 0.36 * Math.max(-1, Math.min(k - 3, 9 - k, 1));
    return Math.round(value * 255).toString(16).padStart(2, '0');
  };
  return `#${part(0)}${part(8)}${part(4)}`;
}
/** Black or white, whichever can be read on a color like #rrggbb */
export function textOn(color = ''): string {
  const [r, g, b] = [1, 3, 5].map((e) => parseInt(color.slice(e, e + 2), 16) || 0);
  return r * 0.299 + g * 0.587 + b * 0.114 > 140 ? '#1d1d1f' : '#fff';
}
