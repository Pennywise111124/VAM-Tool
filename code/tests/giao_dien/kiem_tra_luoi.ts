// Kiểm tra phần tính của trang lưới ảnh nhỏ theo lớp: mã việc, mốc được chọn, vùng cắt. Cách chạy: xem README.md cùng thư mục.
import { area, bestFrame, bounds, crop, maskBounds, taskIds } from '../../vam/frontend/main/src/views/vam/crops';

let passed = 0;
const failed: string[] = [];
function same(name: string, got: any, want: any) {
  const [a, b] = [got, want].map(v => JSON.stringify(v, (_, x) => typeof x === 'number' ? Math.round(x * 1e6) / 1e6 + 0 : x));
  if (a === b) passed++;
  else failed.push(`${name}: ${a}, cần ${b}`);
}
function refuses(name: string, action: () => any) {
  try { action(); failed.push(name + ': không báo lỗi'); } catch { passed++; }
}

same('Đọc mã việc, bỏ mã trùng', taskIds('12, 13,12'), [12, 13]);
for (const bad of [undefined, '', '12,', '0', '-1', '1.5', 'a', ['1', '2']]) refuses('Từ chối ' + JSON.stringify(bad), () => taskIds(bad));
same('Nhận đủ 20 việc', taskIds(Array.from({ length: 20 }, (_, i) => i + 1).join()).length, 20);
refuses('Từ chối 21 việc', () => taskIds(Array.from({ length: 21 }, (_, i) => i + 1).join()));

same('Hộp thẳng', bounds('box2d', { x: 10, y: 20, w: 20, h: 40 }), { left: 10, top: 20, right: 30, bottom: 60 });
same('Hộp xoay 90 độ quanh tâm', bounds('box2d', { x: 10, y: 20, w: 20, h: 40, rotation: 90 }), { left: 0, top: 30, right: 40, bottom: 50 });
same('Elip xoay 90 độ', bounds('ellipse2d', { cx: 10, cy: 10, rx: 5, ry: 8, rotation: 90 }), { left: 2, top: 5, right: 18, bottom: 15 });
same('Đường', bounds('polyline2d', { points: [[1, 7], [9, 2], [3, 3]] }), { left: 1, top: 2, right: 9, bottom: 7 });
same('Không có điểm', bounds('polyline2d', { points: [] }), undefined);

const box = (frame: number, w: number, more = {}) => ({ frame, x: 0, y: 0, w, h: 10, occluded: false, outside: false, ...more });
const pick = (keyframes: any[], excluded_frames: number[] = []) => bestFrame({ kind: 'box2d', data: { keyframes, excluded_frames } })?.frame;
same('Chọn mốc lớn nhất', pick([box(1, 10), box(2, 30), box(3, 20)]), 2);
same('Ưu tiên mốc không bị che', pick([box(1, 10), box(2, 30, { occluded: true })]), 1);
same('Bị che hết thì vẫn chọn mốc lớn nhất', pick([box(1, 10, { occluded: true }), box(2, 30, { occluded: true })]), 2);
same('Bỏ mốc ngoài cảnh và khung đã xóa', pick([box(1, 10), box(2, 30, { outside: true }), box(3, 20)], [3]), 1);
same('Không còn mốc nào', pick([box(1, 10, { outside: true })]), undefined);
same('Mặt nạ lấy khung của nó', bestFrame({ kind: 'mask2d', data: { frame: 42 } })?.frame, 42);
same('Tag không có hình', bestFrame({ kind: 'tag2d', data: { keyframes: [box(1, 10)] } }), undefined);

const pixels = new Uint8ClampedArray(6 * 4 * 4);
for (const [x, y] of [[2, 1], [4, 2]]) pixels[(y * 6 + x) * 4] = 255;
same('Khung bao mặt nạ tính cả điểm cuối', maskBounds(pixels, 6), { left: 2, top: 1, right: 5, bottom: 3 });
refuses('Mặt nạ trống', () => maskBounds(new Uint8ClampedArray(16), 2));

same('Vùng cắt có lề 15%', crop({ left: 100, top: 100, right: 200, bottom: 200 }, 640, 480), { x: 85, y: 85, w: 130, h: 130, left: 15, top: 15, right: 115, bottom: 115 });
same('Lề ít nhất 6 điểm ảnh', crop({ left: 100, top: 100, right: 102, bottom: 102 }, 640, 480), { x: 94, y: 94, w: 14, h: 14, left: 6, top: 6, right: 8, bottom: 8 });
const edge = crop({ left: -20, top: 400, right: 50, bottom: 600 }, 640, 480);
same('Hộp tràn mép không cắt ra ngoài ảnh', [edge.x >= 0, edge.y >= 0, edge.x + edge.w <= 640, edge.y + edge.h <= 480, area(edge) > 0], [true, true, true, true, true]);
refuses('Hộp nằm hẳn ngoài ảnh', () => crop({ left: 700, top: 0, right: 720, bottom: 20 }, 640, 480));

console.log(`${passed}/${passed + failed.length} mục đạt`);
if (failed.length) throw new Error(failed.join('\n'));
