/** Calls back on a click of a mouse button: 0 left, 2 right. Dragging moves the scene and is no click. Returns what stops it. */
export function onClick(button: 0 | 2, open: (e: PointerEvent) => void) {
  let start: PointerEvent | undefined;
  let far = false;
  const down = (e: PointerEvent) => {
    start = e.button === button ? e : undefined;
    far = false;
  };
  const move = (e: PointerEvent) => {
    if (start && Math.hypot(e.clientX - start.clientX, e.clientY - start.clientY) > 4) far = true;
  };
  const up = (e: PointerEvent) => {
    const from = start;
    start = undefined;
    if (from && !far && e.button === button && from.target === e.target) open(e);
  };
  window.addEventListener('pointerdown', down, true);
  window.addEventListener('pointermove', move, true);
  window.addEventListener('pointerup', up, true);
  return () => {
    window.removeEventListener('pointerdown', down, true);
    window.removeEventListener('pointermove', move, true);
    window.removeEventListener('pointerup', up, true);
  };
}
/** A value that is being typed is kept before its card goes away. */
export function finishTyping() {
  const field = document.activeElement;
  if (field instanceof HTMLElement && field.closest('.object-card')) field.blur();
}
