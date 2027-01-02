// Thay cho 'image-editor', 'pc-render' và 'pc-editor' khi thử VamTools và VamSession không có trình duyệt.
// Tệp này được nạp trước, nên các tệp khác thấy window khi vừa nạp.
(globalThis as any).window ||= { dispatchEvent() {} };
/** Mọi tên bên trong đều có, giá trị là chính tên đó */
const names: any = new Proxy({}, { get: (_, name) => name });
class Shape {}
export class Box {}
export { Shape as Cuboid, Shape as Ellipse, Shape as Line, Shape as Points, Shape as Rect, Shape as ShapeRoot };
export class Polygon {}
export class Tag {}
export const AllActions: string[] = [];
export const Event = {};
export const MsgType = { warning: 'warning', success: 'success' };
export const utils = { createTrackId: () => 'moi' };
export const defineAction = (action: any) => action;
export { names as AnnotateModeEnum, names as OPType, names as SourceType, names as StatusType, names as ToolType, names as UIType };
