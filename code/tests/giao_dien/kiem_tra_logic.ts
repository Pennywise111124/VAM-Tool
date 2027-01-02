// Kiểm tra phần logic dùng chung của giao diện, không cần trình duyệt. Cách chạy: xem README.md cùng thư mục.
import {
  Attrs, ImageKind, Keyframe, cuboidFrom, hits, kindOf, sameGeometry, slicePolygon, toAttrs, toKeyframe, areaOf,
} from '../../vam/frontend/shared/shapes';
import { keyframeProblem, mergeProblem, outsideProblem, redundant, splitProblem, uncovered } from '../../vam/frontend/shared/tracks';
import { Mask, crosses } from '../../vam/frontend/shared/mask';
import { boundChoice, combine, readBound } from '../../vam/frontend/main/src/views/vam/catalogue';
import { abilities, canSee, hasTeam, homeOf, pageBefore, progressOf, setupSteps } from '../../vam/frontend/shared/flow';
import { Definition, carried, clampOrder, fill, keyFrom, leave, noted, raised, regroup, same } from '../../vam/frontend/shared/attributes';
import { EMPTY, Entry, Filter, afterEdit, sourceNote, isEmpty, matches, sorted, united } from '../../vam/frontend/shared/results';
import { Locks } from '../../vam/frontend/shared/locks';
import VamMasks from '../../vam/frontend/image-tool/src/businessNew/vam/VamMasks';

let passed = 0;
const failed: string[] = [];
function check(name: string, ok: boolean, detail: any = '') {
  if (ok) passed++;
  else failed.push(name + ' ' + JSON.stringify(detail));
}
function refuses(name: string, action: () => any, part = '') {
  try {
    action();
    check(name, false, 'không báo lỗi');
  } catch (e: any) {
    check(name, e.message.includes(part), e.message);
  }
}
const image = { width: 640, height: 480 };
const flags = { occluded: false, outside: false };

// Mở rồi lưu khi không sửa gì phải giữ đúng mốc cũ
const stored: Record<string, any> = {
  box2d: { x: 10.123, y: 20.456, w: 100.789, h: 50.111 },
  polygon2d: { points: [[100, 80], [200, 80], [200, 180.337]], holes: [[[150, 90], [190, 90], [190, 120]]] },
  polyline2d: { points: [[1, 2], [30, 40.123], [50, 60]] },
  points2d: { points: [[5, 6], [70.5, 80.25]] },
  ellipse2d: { cx: 300.333, cy: 200, rx: 40.111, ry: 20, rotation: 33.3 },
  cuboid2d: { points: cuboidFrom({ x: 100, y: 100, width: 60, height: 40 }).map((p) => [p.x, p.y]) },
  tag2d: {},
};
Object.entries(stored).forEach(([kind, geometry]) => {
  const before: Keyframe = { frame: 40, ...geometry, ...flags };
  const attrs = toAttrs(kind as ImageKind, before);
  check(kind + ' mở rồi lưu', toKeyframe(kind as ImageKind, attrs, flags, 40, image, before) === before);
  const occluded = toKeyframe(kind as ImageKind, attrs, { occluded: true }, 40, image, before);
  check(kind + ' bị che giữ hình', occluded.occluded && sameGeometry(occluded, before), occluded);
  const outside = toKeyframe(kind as ImageKind, attrs, { outside: true }, 40, image, before);
  check(kind + ' ra khỏi cảnh', JSON.stringify(outside) === '{"frame":40,"occluded":false,"outside":true}', outside);
  check(kind + ' vẫn ra khỏi cảnh', toKeyframe(kind as ImageKind, attrs, { outside: true }, 40, image, outside) === outside);
  const back = toKeyframe(kind as ImageKind, attrs, {}, 40, image, outside);
  check(kind + ' trở lại cảnh', !back.outside && sameGeometry(back, before), back);
});
for (let rotation = 0; rotation < 360; rotation += 7.31) {
  const before: Keyframe = { frame: 1, x: 200, y: 150, w: 90.5, h: 30.25, ...(rotation ? { rotation } : {}), ...flags };
  const attrs = toAttrs('box2d', before);
  check('hộp xoay ' + rotation, toKeyframe('box2d', attrs, flags, 1, image, before) === before);
  const minus = toKeyframe('box2d', { ...attrs, rotation: rotation - 360 }, flags, 1, image, before);
  check('góc âm ' + rotation, minus === before, minus);
}
const quarter = toAttrs('box2d', { x: 100, y: 100, w: 40, h: 20, rotation: 90 });
check('góc trên trái sau khi xoay 90 độ', Math.abs(quarter.x! - 130) < 1e-9 && Math.abs(quarter.y! - 90) < 1e-9, quarter);

// Hình vừa vẽ
const draw = (kind: ImageKind, attrs: Attrs) => toKeyframe(kind, attrs, {}, 1, image);
check('hộp kéo ngược', JSON.stringify(draw('box2d', { x: 50, y: 60, width: -20, height: -30 })) ===
  '{"frame":1,"x":30,"y":30,"w":20,"h":30,"occluded":false,"outside":false}');
check('hộp tràn mép bị cắt', draw('box2d', { x: 600, y: 10, width: 100, height: 10 }).w === 40);
refuses('hộp ngoài ảnh', () => draw('box2d', { x: 700, y: 10, width: 10, height: 10 }), 'outside the image');
check('không ghi góc 0', !('rotation' in draw('box2d', { x: 1, y: 1, width: 5, height: 5, rotation: 360 })));
const moved = draw('polygon2d', {
  x: 5, y: 7, points: [{ x: 0, y: 0 }, { x: 50, y: 0 }, { x: 50, y: 50 }, { x: 0, y: 0 }],
  innerPoints: [{ points: [{ x: 30, y: 10 }, { x: 40, y: 10 }, { x: 40, y: 20 }] }],
});
check('đa giác đã dịch, bỏ đỉnh lặp', JSON.stringify(moved.points) === '[[5,7],[55,7],[55,57]]', moved);
check('lỗ dịch cùng đa giác', JSON.stringify(moved.holes) === '[[[35,17],[45,17],[45,27]]]', moved);
refuses('đa giác thẳng hàng', () => draw('polygon2d', { points: [{ x: 0, y: 0 }, { x: 5, y: 5 }, { x: 9, y: 9 }] }), 'enough area');
refuses('đường một điểm', () => draw('polyline2d', { points: [{ x: 1, y: 1 }, { x: 1, y: 1 }] }), '2 different');
check('một điểm của công cụ gốc', JSON.stringify(draw('points2d', { x: 3, y: 4 }).points) === '[[3,4]]');
refuses('hộp khối trùng góc', () => draw('cuboid2d', { points: Array(8).fill({ x: 1, y: 1 }) }), '8 different');
check('loại hình theo tên', kindOf('key-point') === 'points2d' && kindOf('rect') === 'box2d' && !kindOf('anchor'));

// Bấm vào hình
const square = toAttrs('polygon2d', { points: [[0, 0], [100, 0], [100, 100], [0, 100]], holes: [[[40, 40], [60, 40], [60, 60], [40, 60]]] });
check('bấm trong đa giác', hits('polygon2d', square, 10, 10));
check('bấm vào lỗ', !hits('polygon2d', square, 50, 50));
check('bấm hộp xoay', hits('box2d', quarter, 120, 95) && !hits('box2d', quarter, 102, 110));
check('bấm góc hộp quanh elip', !hits('ellipse2d', toAttrs('ellipse2d', { cx: 50, cy: 50, rx: 50, ry: 20 }), 3, 32));
check('bấm gần đường', hits('polyline2d', toAttrs('polyline2d', { points: [[0, 0], [100, 0]] }), 50, 4));

// Cắt đa giác
const box = [[0, 0], [100, 0], [100, 100], [0, 100]];
const halves = slicePolygon(box, [[[70, 70], [80, 70], [80, 80]]], [[30, -10], [30, 110]]);
check('cắt đa giác giữ diện tích', Math.abs(areaOf(halves[0].points) - 7000) < 1e-6 && Math.abs(areaOf(halves[1].points) - 3000) < 1e-6, halves);
check('lỗ theo phần chứa nó', halves[0].holes.length === 1 && halves[1].holes.length === 0);
const bent = slicePolygon(box, [], [[-5, 50], [50, 50], [50, 105]]);
check('cắt theo đường gấp khúc', Math.abs(areaOf(bent[0].points) - 7500) < 1e-6 && Math.abs(areaOf(bent[1].points) - 2500) < 1e-6, bent);
const reversed = slicePolygon(box, [], [[50, 105], [50, 50], [-5, 50]]);
check('cắt theo chiều ngược', Math.abs(areaOf(reversed[1].points) - 2500) < 1e-6, reversed);
refuses('đường cắt chưa qua hết', () => slicePolygon(box, [], [[-5, 50], [50, 50]]), 'exactly twice');
refuses('đường cắt qua lỗ', () => slicePolygon(box, [[[40, 40], [60, 40], [60, 60], [40, 60]]], [[50, -5], [50, 105]]), 'hole');

// Gộp, tách, ra khỏi cảnh
const at = (frame: number, outside = false, kind = 'box2d') => ({ kind, frame, outside });
check('gộp được', mergeProblem([at(1), at(2)], [at(3)]) === '');
check('gộp trùng khung', mergeProblem([at(1), at(2)], [at(2), at(3)]).includes('frames 2'));
check('khác loại hình cùng khung vẫn gộp', mergeProblem([at(1)], [at(1, false, 'polygon2d')]) === '');
const [hidden, shown] = [at(2, true), at(2)];
check('gộp bỏ mốc ra khỏi cảnh', redundant([at(1), hidden], [shown])[0] === hidden && redundant([shown], [hidden])[0] === hidden);
check('tách được', splitProblem([at(1), at(2)], 2) === '');
check('không tách ở khung đầu', splitProblem([at(2), at(3)], 2) !== '');
check('không tách phần toàn mốc ngoài cảnh', splitProblem([at(1), at(2, true)], 2) !== '');
check('giữ một khung trong cảnh', outsideProblem([at(1), at(2, true)], 'box2d', 1) !== '' && outsideProblem([at(1), at(2)], 'box2d', 1) === '');

// Đa giác tự cắt
const [p, q, r, s] = [[0, 0], [10, 0], [10, 10], [0, 10]];
check('đa giác thường không tự cắt', !crosses([p, q, r, s]) && !crosses([p, q, r]) && !crosses([p, q, q, r, s]));
check('hình nơ tự cắt', crosses([p, r, q, s]));

// Tách một vật đã rời cảnh thì các khung trống phía sau vẫn trống
const five = [1, 2, 3, 4, 5];
check('khung trống sau Outside phải bỏ theo', String(uncovered([at(1), at(3, true)], [at(1)], 3, five)) === '4,5');
check('chỉ tới mốc kế tiếp', String(uncovered([at(1), at(3, true), at(5)], [at(1)], 3, five)) === '4');
check('mốc thường hoặc không còn hình phía trước thì thôi', !uncovered([at(1), at(3)], [at(1)], 3, five).length && !uncovered([at(1), at(3, true)], [at(1, true)], 3, five).length);

// Hộp tự tính giữa hai mốc
const made = (frame: number) => ({ ...at(frame), computed: true });
check('hộp tự tính không thay được mốc duy nhất', outsideProblem([at(1), made(2)], 'box2d', 1) !== '' && outsideProblem([at(1), made(2), at(3)], 'box2d', 1) === '');
const mid = [at(1), at(2), at(3)];
check('hộp tự tính không cản gộp', mergeProblem([at(1), made(2), at(3)], [at(2)]) === '' && mergeProblem([at(2)], [at(1), made(2), at(3)]) === '');
const [drawnBox, madeBox, lost] = [at(2), made(2), at(2, true)];
check('gộp giữ hình vẽ, bỏ hộp tự tính', redundant([madeBox], [drawnBox])[0] === madeBox && redundant([drawnBox], [madeBox])[0] === madeBox);
check('gộp giữ mốc ra khỏi cảnh hơn hộp tự tính', redundant([madeBox], [lost])[0] === madeBox && redundant([lost], [madeBox])[0] === madeBox);
check('bỏ được mốc ở giữa', keyframeProblem(mid, 'box2d', 2) === '');
check('không bỏ mốc đầu, bỏ được mốc cuối', keyframeProblem(mid, 'box2d', 1) !== '' && keyframeProblem(mid, 'box2d', 3) === '');
check('bỏ được mốc trước mốc ngoài cảnh, không bỏ mốc ngay sau nó', keyframeProblem([at(1), at(2), at(3, true)], 'box2d', 2) === '' && keyframeProblem([at(1), at(2, true), at(3)], 'box2d', 3) !== '');
check('hộp tự tính luôn đặt được mốc', keyframeProblem([at(1), made(2), at(3)], 'box2d', 2) === '');
check('mốc cạnh hộp tự tính nhìn tới mốc xa', keyframeProblem([at(1), made(2), at(3), made(4), at(5)], 'box2d', 3) === '');
check('khung không có hộp', keyframeProblem(mid, 'box2d', 9) !== '' && keyframeProblem(mid, 'box2d', NaN) !== '');

// Mặt nạ
const count = (mask: Mask) => mask.pixels.reduce((a, b) => a + b, 0);
const paint = (...boxes: number[][]) => {
  const mask = new Mask(60, 40);
  boxes.forEach(([x, y, w, h]) => mask.polygon([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], 1));
  return mask;
};
const mask = paint([5, 5, 30, 20], [50, 30, 5, 5]);
const total = count(mask);
const rest = mask.slice([[15, 0], [15, 39]])!;
check('cắt mặt nạ không mất điểm', !!rest && count(mask) + count(rest) === total, [count(mask), rest && count(rest), total]);
check('phần nhỏ tách ra', !!rest && count(rest) >= 180 && count(rest) <= 220, rest && count(rest));
check('phần không bị cắt ở lại', mask.pixels[32 * 60 + 52] === 1);
check('hai phần không chồng nhau', !!rest && !rest.pixels.some((e, i) => e && mask.pixels[i]));
check('đường cắt chưa qua hết', paint([5, 5, 30, 20]).slice([[15, 0], [15, 12]]) === undefined);
check('cắt chéo', !!paint([5, 5, 30, 20]).slice([[0, 0], [45, 32]]));

const apart = paint([5, 5, 10, 10], [40, 5, 12, 12]);
const taken = apart.slice([[25, 0], [25, 30]])!;
check('tách hai mảng rời', !!taken && count(taken) === 100 && count(apart) === 144 && apart.pixels[10 * 60 + 45] === 1, [taken && count(taken), count(apart)]);
check('mảng rời nằm cùng một phía', paint([5, 5, 10, 10], [40, 5, 12, 12]).slice([[0, 30], [55, 30]]) === undefined);
check('đường đi giữa một mảng', paint([5, 5, 10, 10]).slice([[25, 0], [25, 30]]) === undefined);
check('cắt dở một mảng không tách mảng khác', paint([5, 5, 10, 10], [40, 5, 12, 12]).slice([[10, 0], [10, 8]]) === undefined);
check('đường vẽ ngoài hai mảng không tách', paint([5, 15, 10, 10], [40, 15, 12, 12]).slice([[25, 0], [25, 10]]) === undefined);
check('khe rộng một điểm ảnh', count(paint([5, 5, 10, 10], [16, 5, 12, 12]).slice([[15.5, 0], [15.5, 30]])!) === 100);
check('cắt dở quá giữa một mảng', paint([5, 5, 10, 10], [40, 5, 12, 12]).slice([[10, 0], [10, 12]]) === undefined);
const three = paint([5, 5, 10, 10], [5, 25, 10, 10], [40, 5, 15, 15]);
const pair = three.slice([[25, 0], [30, 38]])!;
check('ba mảng rời tách theo phía', !!pair && count(pair) === 200 && count(three) === 225, [pair && count(pair), count(three)]);

const masks = new VamMasks('1');
const make = (frame: number, ...boxes: number[][]) => {
  const item = masks.add(frame, 'vehicle', 60, 40);
  Object.assign(item, { mask: paint(...boxes), rev: 3, changed: false });
  return item;
};
const [a, b] = [make(1, [0, 0, 10, 10]), make(1, [10, 0, 10, 10])];
masks.join(a, b);
check('gộp mặt nạ', count(a.mask) === 200 && masks.list.length === 1 && masks.frames.has(1));
masks.restore();
check('hoàn tác gộp', count(a.mask) === 100 && masks.list.length === 2 && !b.changed);
masks.restore(true);
check('làm lại gộp', count(a.mask) === 200 && masks.list.length === 1);
masks.saved({ ops: [], ids: new Map([[a, 'moi']]), removed: [b] }, new Map([['moi', 1]]));
check('sau khi lưu không còn thay đổi', masks.frames.size === 0, [...masks.frames]);
masks.restore();
check('hoàn tác sau khi lưu tạo mặt nạ mới', b.rev === 0 && b.changed && a.id === 'moi' && a.changed && masks.list.length === 2);
const piece = masks.slice(a, [[5, -1], [5, 12]]);
check('cắt thành vật mới', piece.track !== a.track && count(piece.mask) + count(a.mask) === 100);
masks.restore();
check('hoàn tác cắt', count(a.mask) === 100 && masks.list.length === 2 && !masks.list.includes(piece));
refuses('không gộp khác lớp', () => masks.join(a, Object.assign(make(1), { classKey: 'sign' })), 'different classes');

// Bản kê khung từ máy chủ
const row = (id: number, name: string, folders: string[]) => ({ data_id: id, name, files: folders.map((folder, i) => ({ folder, file_id: id * 10 + i, name })) });
const images = { dataset_id: 1, type: 'IMAGE', source_version: 'v', classes: [{ class_id: 7, name: 'Xe', key: 'vehicle' }], data: [row(12, '41', ['image_0']), row(11, '40', ['image_0'])] };
const clouds = { dataset_id: 2, type: 'LIDAR_FUSION', source_version: 'v', classes: [{ class_id: 8, name: 'Xe', key: 'vehicle' }],
  data: [row(21, '40', ['lidar_point_cloud_0', 'camera_config', 'camera_image_0']), row(22, '41', ['lidar_point_cloud_0', 'camera_config', 'camera_image_0'])] };
const manifest = combine(readBound(images), readBound(clouds), []);
check('bản kê đủ khung, đúng thứ tự', manifest.frames.map((e) => e.idx).join() === '40,41');
check('bản kê đủ ba tệp', manifest.frames[0].assets.map((e: any) => e.asset_key + e.file_id).join() === 'image110,cloud210,calibration211', manifest.frames[0]);
check('bộ đã gắn giữ lớp', manifest.datasets.every((e) => e.bound && e.classes[0].key === 'vehicle'));
check('chọn bộ đã gắn', JSON.stringify(boundChoice([images, clouds])) === '{"image":1,"lidar":2}');
refuses('thiếu khung LiDAR', () => combine(readBound(images), readBound({ ...clouds, data: clouds.data.slice(1) }), []), 'different number');

// Luồng trang: mỗi vai thấy trang nào, vào đâu sau khi đăng nhập
const who = (is_lead: boolean, ...roles: string[][]) => ({ user_id: 1, username: 'a', is_lead, projects: roles.map((r, n) => ({ project_id: n + 1, name: 'p', roles: r })) });
const seen = (me: any) => ['', 'manages', 'prepares', 'lead'].filter((need) => canSee(need || undefined, me)).join();
check('Người gán vào hàng việc, chỉ thấy việc', homeOf(who(false, ['annotator'])) === '/vam-tasks/mine' && seen(who(false, ['annotator'])) === '');
check('Người duyệt vào hàng việc', homeOf(who(false, ['review2'])) === '/vam-tasks/mine');
check('Quản lý vào danh sách dự án, không thấy tài khoản', homeOf(who(false, ['manager'])) === '/vam-projects/list' && seen(who(false, ['manager'])) === ',manages,prepares');
check('Vừa quản lý vừa gán thì vào hàng việc', homeOf(who(false, ['manager'], ['annotator'])) === '/vam-tasks/mine' && abilities(who(false, ['manager'], ['annotator'])).manages);
check('Lead chưa có dự án vẫn vào dự án và thấy đủ', homeOf(who(true)) === '/vam-projects/list' && seen(who(true)) === ',manages,prepares,lead');
check('Người mới chưa có dự án', homeOf(who(false)) === '/vam-tasks/mine' && seen(who(false)) === ',prepares');
const member = (user_id: number, role: string, active = true) => ({ user_id, role, active });
check('Một người giữ ba vai chưa đủ nhóm', !hasTeam([member(1, 'annotator'), member(1, 'review1'), member(1, 'review2')]));
check('Hai người cho ba vai chưa đủ nhóm', !hasTeam([member(1, 'annotator'), member(1, 'review1'), member(2, 'review1'), member(2, 'review2')]));
check('Đủ nhóm khi xếp được ba người khác nhau', hasTeam([member(1, 'annotator'), member(1, 'review1'), member(2, 'review1'), member(3, 'review2')]));
check('Người đã dừng không tính', !hasTeam([member(1, 'annotator'), member(2, 'review1'), member(3, 'review2', false)]));
const team3 = [member(1, 'annotator'), member(2, 'review1'), member(3, 'review2')];
const known1 = { datasets: [{}], sequences: [{ status: 'ready' }] };
const nextOf = (...a: Parameters<typeof setupSteps>) => setupSteps(...a).find((x) => !x.done)?.title;
check('Bước tiếp của dự án mới', nextOf([], { datasets: [], sequences: [] }, []) === 'Add members');
check('Bước tiếp khi đoạn hỏng', nextOf(team3, { datasets: [{}], sequences: [{ status: 'failed' }] }, []) === 'Attach data and register a sequence');
check('Bước tiếp khi chưa có việc', nextOf(team3, known1, []) === 'Create tasks');
check('Bước tiếp khi còn việc chưa giao', nextOf(team3, known1, [{ state: 'unassigned' }, { state: 'accepted' }]) === 'Assign tasks');
check('Bước tiếp khi đang làm', nextOf(team3, known1, [{ state: 'review1' }, { state: 'accepted' }]) === 'Label and review');
const p3 = progressOf([{ state: 'rework' }, { state: 'review2' }, { state: 'accepted' }]);
check('Tiến độ dự án', p3.drawing === 1 && p3.reviewing === 1 && p3.percent === 33 && progressOf([]).percent === 0, p3);

// Thuộc tính, thứ tự trước sau và nhóm
const define = (key: string, type: any, mutable: boolean, options: any, value: any, active = true): Definition => ({ key, name: key, type, mutable, options, default: value, active });
const definitions = [define('mau', 'select', false, ['do', 'xanh'], 'do'), define('den', 'checkbox', true, null, false), define('ghe', 'number', false, { min: 1, max: 9, step: 1 }, 4), define('cu', 'text', false, null, '', false)];
const json = JSON.stringify;
check('điền giá trị ban đầu', json(fill(definitions, {}, false)) === '{"mau":"do","ghe":4}' && json(fill(definitions, {})) === '{"mau":"do","den":false,"ghe":4}');
check('bỏ giá trị lớp không nhận', json(fill(definitions, { mau: 'vang', ghe: 12, la: 1 }, false)) === '{"mau":"do","ghe":4}');
check('giữ giá trị của thuộc tính đã ngừng', fill(definitions, { cu: 'x' }, false).cu === 'x' && !('cu' in fill(definitions, {}, false)));
check('giá trị ban đầu không phải thay đổi', same(definitions, undefined, { mau: 'do' }, false) && !same(definitions, {}, { mau: 'xanh' }, false));
const mark: any = { frame: 1, x: 1 };
check('mở rồi lưu không đổi mốc', noted(definitions, mark, mark, { values: {}, z: 0 }, true) === mark);
check('mốc mang thuộc tính và thứ tự', json(noted(definitions, mark, mark, { values: { den: true }, z: 3 }, true)) === '{"frame":1,"x":1,"attributes":{"den":true},"z":3}');
check('3D không có thứ tự', !('z' in noted([], { ...mark, x: 2 }, mark, { z: 3 }, false)));
const line = [[1, 'a'], [2, 'a'], [3, 'a'], [4, 'b'], [5, 'a']].map(([frame, v]) => ({ frame: frame as number, v }));
check('giá trị áp dụng tới lần đổi sau', carried(line, 2, (e) => e.v).map((e) => e.frame).join() === '2,3');
check('áp dụng tới hết khi không đổi nữa', carried(line, 5, (e) => e.v).length === 1 && carried(line, 9, (e) => e.v).length === 0);
check('đưa lên trên và xuống dưới', raised(0, [0, 2], 1) === 3 && raised(0, [0, 2], -1) === -1 && raised(5, [1], 1) === 5 && raised(1, [], 1) === 1);
check('thứ tự nằm trong giới hạn', clampOrder(1e9) === 100000 && clampOrder(NaN) === 0 && clampOrder(1.6) === 2);
const people = [{ id: 'a' }, { id: 'b' }, { id: 'c', group: 2 }, { id: 'd', group: 2 }];
const shown2 = (m: Map<string, any>) => json([...m].map(([k, v]) => k + (v || '-')));
check('nhóm mới lấy số chưa dùng', shown2(regroup(people, 'a', 'b')) === '["a3","b3"]');
check('thêm vào nhóm sẵn có', shown2(regroup(people, 'c', 'a')) === '["c2","a2"]');
check('lấy vật ra, nhóm còn một thì bỏ', shown2(regroup(people, 'c', 'd')) === '["d-","c-"]');
check('chuyển nhóm không để lại nhóm một vật', shown2(regroup(people, 'a', 'c')) === '["a3","c3","d-"]');
check('rời nhóm', shown2(leave(people, 'c')) === '["c-","d-"]' && leave(people, 'a').size === 0);
check('mã thuộc tính từ tên tiếng Việt', keyFrom('Màu xe', []) === 'mau_xe' && keyFrom('Đèn', ['den']) === 'den_2' && /^[a-z][a-z0-9_]{0,31}$/.test(keyFrom('1' + 'x'.repeat(90), [])));

const defs = [
  { key: 'color', name: 'Color', type: 'select', mutable: false, options: ['Red', 'Blue'], active: true },
  { key: 'brake', name: 'Brake', type: 'checkbox', mutable: true, active: true },
  { key: 'seats', name: 'Seats', type: 'number', mutable: false, options: { min: 1, max: 50, step: 1 }, active: true },
] as any as Definition[];
const entry = (name: string, data: any = {}, more: any = {}): Entry => ({ track: 't' + name, name, classId: '1', data, hidden: false, locked: false, ...more });
const finds = (f: Partial<Filter>, e: Entry) => matches({ ...EMPTY, ...f }, e, defs);
check('bộ lọc trống nhận mọi vật', isEmpty(EMPTY) && finds({}, entry('5')) && isEmpty({ ...EMPTY, attribute: 'color', order: '-id' }));
check('tìm theo số, có hay không có dấu #', finds({ text: ' #12 ' }, entry('112')) && !finds({ text: '12' }, entry('21')));
check('lọc theo lớp', finds({ classId: '1' }, entry('1')) && !finds({ classId: '2' }, entry('1')));
check('lọc theo trạng thái', finds({ state: 'occluded' }, entry('1', { occluded: true })) && !finds({ state: 'keyframe' }, entry('1', { computed: true }))
  && finds({ state: 'locked' }, entry('1', {}, { locked: true })) && !finds({ state: 'hidden' }, entry('1')) && finds({ state: 'shape' }, entry('1', { single: true })));
check('lọc theo giá trị thuộc tính', finds({ attribute: 'color', value: 'Blue' }, entry('1', { fixed: { color: 'Blue' } })) && !finds({ attribute: 'color', value: 'Red' }, entry('1', { fixed: { color: 'Blue' } }))
  && finds({ attribute: 'brake', value: 'true' }, entry('1', { values: { brake: true } })) && finds({ attribute: 'seats', value: '4' }, entry('1', { fixed: { seats: 4 } })));
const from = (source: any) => entry('1', {}, { source });
check('lọc theo nguồn', ['manual', 'ai', 'ai_edited'].every((a) => ['manual', 'ai', 'ai_edited'].every((b) => finds({ source: a as any }, from(b)) === (a === b))));
check('nhãn chưa lưu là vẽ tay', finds({ source: 'manual' }, entry('1')) && !finds({ source: 'ai' }, entry('1')));
check('nguồn cũng là một điều kiện lọc', !isEmpty({ ...EMPTY, source: 'ai' }) && !finds({ source: 'ai', classId: '2' }, from('ai')));
check('chỉ nhãn AI có ghi chú nguồn', [undefined, 'manual', 'ai', 'ai_edited'].map((e: any) => sourceNote(e)).join() === ',,AI,AI edited');
check('nhãn AI được sửa thì đổi nguồn', afterEdit('ai') === 'ai_edited' && afterEdit('manual') === 'manual' && afterEdit('ai_edited') === 'ai_edited');
check('lớp không có thuộc tính thì không khớp', !matches({ ...EMPTY, attribute: 'color', value: 'Red' }, entry('1'), []));
check('xếp theo số', sorted(['10', '2', '1'], (e) => e, 'id').join() === '1,2,10' && sorted(['10', '2', '1'], (e) => e, '-id').join() === '10,2,1');
check('gộp thuộc tính các lớp', json(united([defs, [{ ...defs[0], options: ['Red', 'Green'] }] as any]).map((e) => e.options)[0]) === '["Red","Blue","Green"]');
const locks = new Locks();
const part = (trackId: string) => ({ userData: { trackId } });
locks.set(['a', 'b']);
check('khóa chặn sửa và xóa', locks.stops('update-transform', { object: part('a') }) && locks.stops('update-transform', { objects: [part('c'), part('b')] })
  && locks.stops('delete-object', [part('b')]) && locks.stops('delete-object', [{ objects: [part('a')] }]) && locks.stops('update-track-data', { tracks: { trackId: 'a' } }));
check('vật khác và lệnh khác vẫn chạy', !locks.stops('update-transform', { object: part('c') }) && !locks.stops('select-object', part('a')) && !locks.stops('add-object', part('a')));
locks.set(['a', 'c']);
check('khóa thêm khi mới khóa một phần', locks.has('a') && locks.has('c'));
locks.set(['a', 'c']);
check('mở khóa khi đã khóa hết', !locks.has('a') && !locks.has('c') && locks.has('b'));

// Nét mới chỉ lấy phần chồng của chính nó, phần chồng cũ ở nơi khác giữ nguyên
const layers = new VamMasks('3');
const layer = (...boxes: number[][]) => Object.assign(layers.add(1, 'vehicle', 60, 40), { mask: paint(...boxes), rev: 1, changed: false });
const [upper, lower] = [layer([0, 0, 20, 10]), layer([10, 0, 20, 10])];
layers.remember([upper]);
layers.cover(upper, paint([40, 0, 5, 5]), () => false);
check('nét ở chỗ khác không đụng phần chồng cũ', count(lower.mask) === 200 && !lower.changed);
layers.cover(upper, paint([10, 0, 5, 10]), () => false);
check('nét mới lấy đúng phần nó đè', count(lower.mask) === 150 && lower.changed);
check('mặt nạ khóa không mất phần bị đè', (layers.cover(upper, paint([15, 0, 5, 10]), () => true), count(lower.mask) === 150));

check('Close về đúng trang trước', pageBefore('/datasets/data?id=2') === '/#/datasets/data?id=2' && pageBefore('/vam-projects/7/tasks') === '/#/vam-projects/7/tasks');
check('Close không có trang trước thì về trang đầu', [null, '', '/login?redirect=x', '//evil.test', '/models/list'].every((x) => pageBefore(x) === '/#/'));

const sheet = new VamMasks('2');
const put = (frame: number, track: string) => Object.assign(sheet.add(frame, 'vehicle', 4, 4), { track, rev: 1, changed: false });
const [m1, m2, m3] = [put(1, 'x'), put(2, 'x'), put(1, 'y')];
sheet.setAttribute(m1, definitions[0], 'xanh');
check('thuộc tính cố định áp dụng mọi khung của mặt nạ', m1.attributes.mau === 'xanh' && m2.attributes.mau === 'xanh' && !m3.noted && sheet.frames.size === 2);
sheet.restore();
check('hoàn tác thuộc tính mặt nạ', !m1.attributes.mau && !m2.attributes.mau);
check('mặt nạ lên trên cùng', sheet.raise(m1, 1) && m1.z === 1 && !sheet.raise(m1, 1));
sheet.setGroup(m1, 'y');
check('nhóm hai mặt nạ', m1.group === 1 && m2.group === 1 && m3.group === 1);
sheet.change('c', 'l', () => definitions).then((e) => {
  const [first] = e.ops;
  check('đổi ghi chú không tải lại mặt nạ', e.ops.length === 3 && e.ops.every((x) => x.op === 'update'), e.ops);
  check('lệnh mang đủ ghi chú', first.data.group === 1 && first.data.z === 1 && first.data.attributes.mau === 'do', first);
  sheet.saved(e, new Map([[m1.id, 2], [m2.id, 2], [m3.id, 2]]));
  check('lưu ghi chú xong hết thay đổi', sheet.frames.size === 0 && m1.rev === 2);
  finish();
});
function finish() {
failed.forEach((e) => console.log('HỎNG', e));
console.log(`${passed}/${passed + failed.length} mục đạt`);
process.exit(failed.length ? 1 : 0);
}
