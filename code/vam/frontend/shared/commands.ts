/** Names and keys of the tools in the editors. The rail, its menus and the shortcut help all read from here. */
export type EditorKind = 'box2d' | 'mask2d' | 'box3d';

export const NAMES: Record<string, string> = {
  select: 'Select', pan: 'Move the image', zoom: 'Zoom to an area', fit: 'Fit to screen', hide: 'Hide the selected object', only: 'Show only the selected object', lock: 'Lock the selected object', project: 'Project boxes on images',
  box2d: 'Box', polygon2d: 'Polygon', polyline2d: 'Polyline', points2d: 'Points', ellipse2d: 'Ellipse', cuboid2d: 'Cuboid', tag2d: 'Tag',
  create: 'Cuboid', translate: 'Move with handles', rotateLeft: 'Rotate left', rotateRight: 'Rotate right',
  brush: 'Brush', eraser: 'Eraser', polygon: 'Polygon', maskCut: 'Polygon eraser', rect: 'Rectangle', finish: 'Finish polygon', add: 'New mask',
  hole: 'Cut a hole', fillHoles: 'Fill holes', cut: 'Trim the second shape', cutFirst: 'Trim the first shape', join: 'Join two polygons', slice: 'Slice with a line', simplify: 'Simplify',
  front: 'Bring to front', back: 'Send to back',
  keyframe: 'Keyframe on or off', occluded: 'Occluded', outside: 'Outside the scene', group: 'Group with…', merge: 'Merge with…', split: 'Split from this frame',
  attach: 'Add another shape…', delete: 'Delete',
  undo: 'Undo', redo: 'Redo', again: 'Draw the last shape again', help: 'Shortcuts',
};

/** What each tool is for, in one sentence. Shown in the shortcut help and next to the tool. */
export const USES: Record<string, string> = {
  select: 'Click an object to select it. Also stops drawing.', pan: 'Drag the image to another place.', zoom: 'Drag around an area to enlarge it.',
  fit: 'Show the whole scene again.', hide: 'Hide the selected object on all frames. Press again to show it, or use the eye on its card.',
  lock: 'Keep the selected object from being changed by mistake. Press again to unlock it. The lock is gone when the page is loaded again.',
  only: 'Hide everything but the selected object. With nothing selected, all objects are hidden. Press again to go back.', project: 'Draw the 3D boxes on the camera images.',
  box2d: 'Draw a rectangle around an object.', polygon2d: 'Click point by point along the outline of an object.', polyline2d: 'Draw an open line, such as a lane line.',
  points2d: 'Mark single points.', ellipse2d: 'Draw a circle or an oval.', tag2d: 'Describe the whole frame, such as the weather. It has no shape.',
  again: 'Start the same shape as last time.', create: 'Draw a 3D box around an object in the point cloud.', translate: 'Show arrows on the selected box and drag them to move it.',
  rotateLeft: 'Turn the selected box a little to the left.', rotateRight: 'Turn the selected box a little to the right.',
  brush: 'Paint the object.', eraser: 'Remove painted pixels.', polygon: 'Click along the outline, the inside is filled.', maskCut: 'Click around an area to remove it from the mask.',
  rect: 'Drag to fill a rectangle.', finish: 'Close the polygon and fill it.', add: 'Start a mask for another object.',
  hole: 'Remove an area inside the shape.', fillHoles: 'Close all holes of the shape.', cut: 'Remove the overlap from the second shape.', cutFirst: 'Remove the overlap from the first shape.',
  join: 'Make one polygon of two that touch.', slice: 'Draw a line to divide one object into two.', simplify: 'Leave out points that hardly change the shape. Press again for fewer points.', front: 'Place the object above the others.', back: 'Place the object below the others.',
  keyframe: 'Keep this position as fixed. Frames between keyframes are filled in.', occluded: 'Mark the object as partly hidden.', outside: 'Say that the object has left the scene from this frame.',
  group: 'Connect objects that belong together, such as a rider and a bicycle.', merge: 'Make one track of two that are the same object.', split: 'Start a new track from this frame on.',
  attach: 'Add a second shape to the same object.', delete: 'Delete the selected object, after a question. A track is deleted on every frame. Use Outside for frames where it is not visible.',
  undo: 'Take back the last change.', redo: 'Bring back the change you undid.', help: 'Open this list.',
  shapes: 'More shapes to draw.', edit: 'Holes, trimming, joining and order.', object: 'State, group and removal of the selected object.',
  view: 'Fit, hide labels and show or hide panels.', display: 'Image boxes, background, point size, brightness, colors and measuring circles.', info: 'Size of the scene and number of points.',
};

const COMMON: Record<string, string> = {
  occluded: 'O', outside: 'Shift+O', group: 'Shift+G', merge: 'Shift+M', split: 'Shift+S', delete: 'Delete',
  undo: 'Ctrl+Z', redo: 'Ctrl+Shift+Z', fit: 'R', hide: 'H', only: 'Shift+H', lock: 'Shift+K', help: '?',
};
const IMAGE = { select: 'Q', slice: 'Shift+X', front: 'PageUp', back: 'PageDown', zoom: 'Shift+Z' };
/** Cuboids are drawn in 3D tasks only. Those already on images are still shown and can be edited. */
export const KEYS: Record<EditorKind, Record<string, string>> = {
  box2d: {
    ...COMMON, ...IMAGE, box2d: 'B', polygon2d: 'P', polyline2d: 'L', points2d: 'D', ellipse2d: 'E', tag2d: 'Shift+T', again: 'N',
    keyframe: 'K', attach: 'Shift+A', hole: 'Shift+D', fillHoles: 'Shift+F', cut: 'Shift+C', join: 'Shift+J', simplify: 'Shift+I',
  },
  mask2d: { ...COMMON, ...IMAGE, brush: 'P', eraser: 'E', polygon: 'L', maskCut: 'Shift+L', rect: 'Shift+R', finish: 'Enter', add: 'N' },
  box3d: { ...COMMON, create: 'F', keyframe: 'K', translate: 'G', rotateLeft: 'Z', rotateRight: 'X', project: 'Shift+P' },
};
['occluded', 'outside', 'split'].forEach((k) => delete KEYS.mask2d[k]);

const SIGNS: Record<string, string> = { ArrowLeft: '←', ArrowRight: '→', Delete: 'Del', PageUp: 'PgUp', PageDown: 'PgDn' };
/** The keys of a combination, as they are written on the keyboard */
export const caps = (combo = '') => (combo ? combo.split('+').map((e) => SIGNS[e] || e) : []);

/** The person moves around with Tab. After the mouse the focus stays with the drawing and not with a button.
    The browser's own :focus-visible turns on with any key, so it cannot tell the two apart. */
let byTab = false;
if (typeof window !== 'undefined') {
  window.addEventListener('keydown', (e) => { if (e.key === 'Tab') byTab = true; }, true);
  window.addEventListener('pointerdown', () => { byTab = false; }, true);
}
export const usingTab = () => byTab;
/** The key is for a button or link that was reached with Tab. One that was only clicked does not count,
    because Space and Enter then still belong to the drawing. */
export const onControl = (e: KeyboardEvent) =>
  byTab && !!(e.target as HTMLElement)?.closest?.('button,a[href],summary,[role=button],[role=menuitem]');

export function comboOf(e: KeyboardEvent) {
  const key = e.key.length === 1 ? e.key.toUpperCase() : e.key;
  if (key === '?') return '?';
  return [e.ctrlKey || e.metaKey ? 'Ctrl' : '', e.altKey ? 'Alt' : '', e.shiftKey ? 'Shift' : '', key].filter(Boolean).join('+');
}
/** The tool of a key press. Undo, redo and turning a 3D box are handled by the editors themselves. */
export function toolOf(kind: EditorKind, e: KeyboardEvent) {
  const combo = comboOf(e);
  const tool = Object.keys(KEYS[kind]).find((k) => KEYS[kind][k] === combo);
  return tool && !['undo', 'redo', 'rotateLeft', 'rotateRight'].includes(tool) ? tool : undefined;
}

export type Row = { text: string; keys: string[]; tool?: string };
const EXTRA: Record<EditorKind, string[]> = { box2d: ['pan', 'cutFirst'], mask2d: [], box3d: ['select', 'info', 'display'] };
/** Everything in the shortcut help. A tool comes with its icon and what it is for. */
export function helpOf(kind: EditorKind): { title: string; rows: Row[] }[] {
  const names: Record<string, string> = { ...NAMES, info: 'Info', display: 'Settings' };
  const tools = (...list: string[]): Row[] => list.filter((k) => KEYS[kind][k] || EXTRA[kind].includes(k))
    .map((k) => ({ tool: k, text: names[k].replace('…', ''), keys: KEYS[kind][k] ? [KEYS[kind][k]] : [] }));
  const row = (text: string, ...keys: string[]): Row => ({ text, keys });
  const draw: Row[] = {
    box2d: [...tools('box2d', 'polygon2d', 'polyline2d', 'points2d', 'ellipse2d', 'tag2d', 'again'), row('Finish the shape', 'Enter'), row('Class of the next shape', '1–9'), row('Class of the selected object', 'T')],
    mask2d: [...tools('brush', 'eraser', 'polygon', 'maskCut', 'rect', 'finish', 'add'), row('Brush size', '[', ']'), row('Brush size', 'Shift+Scroll'), row('Class of new masks', '1–9'), row('Class of the selected mask', 'T')],
    box3d: [...tools('create'), row('Fit the box to the points', 'Drag')],
  }[kind];
  const adjust: Row[] = [...tools('translate', 'rotateLeft', 'rotateRight'), row('Rotate 90°', 'C'), row('Move left or right', 'A', 'D'), row('Move forward or back', 'Q', 'E'), row('Move up or down', 'W', 'S')];
  const view: Row[] = kind === 'box3d'
    ? [...tools('fit', 'hide', 'only', 'lock', 'project', 'display', 'info'), row('Zoom to an object', 'Double-click'), row('Open the card of an object', 'Right click'), row('Show or hide object names', 'M'), row('Top, side and other views', '1–6'), row('Enlarge a camera image', 'Double-click'), row('Turn the point cloud', 'Drag'), row('Zoom', 'Scroll')]
    : [...tools('zoom', 'fit', 'hide', 'only', 'lock'), row('Zoom to an object', 'Double-click'), row('Open the card of an object', 'Right click'), row('Zoom', 'Scroll'), row('Move the image', 'Right click+Drag'), ...(kind === 'mask2d' ? [row('Move the image', 'Space+Drag')] : [])];
  return [
    { title: 'Draw', rows: draw },
    { title: 'Selected object', rows: tools('select', 'keyframe', 'occluded', 'outside', 'group', 'merge', 'split', 'attach', 'delete') },
    kind === 'box3d' ? { title: 'Adjust the box', rows: adjust } : { title: 'Edit the shape', rows: tools('hole', 'fillHoles', 'cut', 'cutFirst', 'join', 'slice', 'simplify', 'front', 'back') },
    { title: 'Frames', rows: [row('Previous or next frame', 'ArrowLeft', 'ArrowRight'), row('Several frames back or forward', 'Shift+ArrowLeft', 'Shift+ArrowRight'), row('First or last frame', 'Home', 'End'), row('Play or pause', 'Shift+Space'), row('Type a frame number', '`')] },
    { title: 'View', rows: view },
    { title: 'Task', rows: [row('Save', 'Ctrl+S'), row('Save and submit', 'Ctrl+Enter'), ...tools('undo', 'redo'), row('Settings for saving, frames and text', 'F2'), row('Cancel or close', 'Esc'), row('Open this list', '?')] },
  ];
}
