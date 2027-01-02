// Kiểm tra đồng hồ thời gian thao tác và chỗ gắn active_ms vào lệnh lưu. Cách chạy: xem README.md cùng thư mục.
import './trinh_ve_gia';
import { PAUSE, WorkClock } from '../../vam/frontend/shared/worktime';
import Session2D from '../../vam/frontend/image-tool/src/businessNew/vam/VamSession';
import VamMasks from '../../vam/frontend/image-tool/src/businessNew/vam/VamMasks';

let passed = 0;
const failed: string[] = [];
function check(name: string, now: any, wanted: any) {
  if (JSON.stringify(now) === JSON.stringify(wanted)) passed++;
  else failed.push(`${name}: ${JSON.stringify(now)}, cần ${JSON.stringify(wanted)}`);
}
let time = 1000, working = true;
const clock = () => new WorkClock<any>(() => working, () => time);
/** Tay cử động đều trong ngần này mili giây */
function work(c: WorkClock<any>, ms: number, step = 100) {
  for (let left = ms; left > 0; left -= step) {
    time += Math.min(step, left);
    c.input(false);
  }
}

let c = clock();
c.input();
work(c, 2000);
check('chưa sửa nhãn nào thì chưa đo', c.spent('a'), undefined);
c.touch(() => 'a');
check('thời gian trước lần sửa tính cho nhãn vừa sửa', c.spent('a'), 2000);
work(c, 1000);
c.touch(() => 'b');
check('nhãn sau nhận phần của nó', [c.spent('a'), c.spent('b')], [2000, 1000]);
time += PAUSE + 1;
c.input();
work(c, 400);
c.touch(() => 'b');
check('dừng tay lâu không tính', c.spent('b'), 1400);
time += PAUSE;
c.input();
c.touch(() => 'b');
check('dừng ngắn vẫn tính', c.spent('b'), 1400 + PAUSE);

c = clock();
c.input();
work(c, 300);
time += 200;
c.leave();
time += 3000;
c.input(false);
time += 1000;
c.input(false);
c.input();
work(c, 500);
c.touch(() => 'a');
check('rời tab không tính, kể cả khi chuột lướt qua cửa sổ', c.spent('a'), 1000);

c = clock();
c.input();
work(c, 400);
c.rest();
time += 3000;
c.input();
work(c, 200);
c.touch(() => 'a');
check('giữ yên chuột trong lúc chờ lưu không tính', c.spent('a'), 600);

c = clock();
c.input();
work(c, 900);
c.touch(() => 'a', () => 'b', () => 'b', () => undefined);
check('một lần sửa ba hình của hai nhãn thì chia đều', [c.spent('a'), c.spent('b')], [450, 450]);
c.ignore(() => c.touch(() => 'x'));
work(c, 100);
check('thay đổi do máy chủ không tính cho ai', c.spent('x'), undefined);
working = false;
work(c, 5000);
working = true;
c.input();
c.touch(() => 'a');
check('lúc chỉ xem không tính', c.spent('a'), 550);

const ops: any[] = [{ id: 'a' }, { id: 'a' }, { id: 'b' }, { id: 'z' }];
let noted = c.note(ops, (e) => e.id);
check('thời gian nằm ở lệnh đầu của mỗi nhãn, chưa đo thì bỏ trống', ops, [{ id: 'a', active_ms: 550 }, { id: 'a' }, { id: 'b', active_ms: 450 }, { id: 'z' }]);
check('lưu hỏng thì thời gian còn nguyên', c.spent('a'), 550);
work(c, 70);
c.touch(() => 'a');
c.sent(noted);
check('sửa trong lúc đang lưu thì để lần sau', [c.spent('a'), c.spent('b')], [70, undefined]);
c.sent(noted);
check('gửi lại không trừ hai lần', c.spent('a'), 70);

// Trang 2D: sự kiện của trình vẽ, lệnh lưu và lần gửi lại
const session: any = Object.create(Session2D.prototype);
const made = clock();
Object.assign(session, {
  clock: made, lease: { leaseId: 'l' }, taskId: '1', taskRev: 1, boxMode: 'manual', masks: {}, homes: new Map(),
  labels: new Map([['m1', { id: 'm1', kind: 'box2d' }]]), trackOfLabel: new Map([['m1', 'a']]),
});
made.input();
work(made, 1500);
made.touch(() => session.timeKey('box2d', 'a'));
work(made, 500);
made.touch(() => session.timeKey('box2d', 'moi'));
const change: any = { created: new Map([['m2', 'moi']]), after: new Map(), homes: new Map(), ops: [{ op: 'update', id: 'm1' }, { op: 'create', id: 'm2', kind: 'box2d' }, { op: 'create', id: 'm3', kind: 'polygon2d' }] };
noted = made.note(change.ops, (op) => session.timeKeyOf(op, change));
check('2D: nhãn cũ và nhãn mới đúng thời gian, hình khác loại là chưa đo', change.ops.map((e: any) => e.active_ms), [1500, 500, undefined]);

// Mặt nạ bị khóa trong lúc chờ lưu, hộp thì vẫn sửa được
const waits = (kind: string, saving: boolean, unconfirmed: boolean) =>
  Object.assign(Object.create(Session2D.prototype), { editor: { bsState: { vam: { kind, unconfirmed }, doing: { saving } } } }).waits;
check('chờ lưu chỉ dừng đồng hồ của mặt nạ', [waits('mask2d', true, false), waits('mask2d', false, true), waits('mask2d', false, false), waits('box2d', true, true)], [true, true, false, false]);

// Mặt nạ: cử động lúc đang tô thuộc về mặt nạ đó, không dồn sang cái sau
(async () => {
  const c = clock();
  const masks = new VamMasks('1', c);
  c.input();
  work(c, 200);
  const first = masks.add(1, 'vehicle', 4, 4);
  work(c, 1000);
  masks.touch(first);
  work(c, 300);
  const second = masks.add(1, 'vehicle', 4, 4);
  work(c, 600);
  masks.touch(second);
  check('mặt nạ: nét tô tính cho đúng mặt nạ', [c.spent(first), c.spent(second)], [1200, 900]);
  first.rev = 1;
  first.changed = false;
  first.mask.pixels[0] = 1;
  const id = first.id;
  masks.remove(first);
  work(c, 1);
  const { ops, times } = await masks.change('FRONT', 'l', () => []);
  check('mặt nạ: xóa cũng mang thời gian, mặt nạ trống thì bỏ', [ops.length, ops[0].id === id, ops[0].active_ms, times.size], [1, true, 1200, 1]);

  failed.forEach((e) => console.log('HỎNG', e));
  console.log(`${passed}/${passed + failed.length} mục đạt`);
  process.exitCode = failed.length ? 1 : 0;
})();
