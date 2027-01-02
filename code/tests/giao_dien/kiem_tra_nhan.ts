// Kiểm tra phần khai báo lớp, thuộc tính và đọc JSON nhãn của CVAT. Chạy như kiem_tra_logic.ts, xem README.md.
import { problemsOf, readCvat, toAttributes, toCvat, toPreview, toRow } from '../../vam/frontend/main/src/views/vam/labels';
import { discardedTime, duration, sourceName } from '../../vam/frontend/main/src/views/vam/times';
import { listsOf, summary } from '../../vam/frontend/main/src/views/vam/packages';

let passed = 0;
const failed: string[] = [];
function check(name: string, ok: boolean, detail: any = '') {
  if (ok) passed++;
  else failed.push(name + ' ' + JSON.stringify(detail));
}
const color = { key: 'color', name: 'Color', type: 'select', mutable: false, options: ['white', 'black'], default: 'black', active: true };
const speed = { key: 'speed', name: 'Speed', type: 'number', mutable: true, options: { min: 0, max: 50, step: 1 }, default: 0, active: true };
const old = { key: 'old', name: 'Old', type: 'text', mutable: false, options: null, default: '', active: false };
const classes = [{ key: 'vehicle', name: 'Vehicle', attributes: [color, speed, old] }, { key: 'sign', name: 'Traffic sign', attributes: [] }];
const attr = (e: any = {}) => ({ name: 'Color', input_type: 'select', mutable: false, values: ['white', 'black'], default_value: 'black', ...e });
const read = (labels: any) => readCvat(JSON.stringify(labels), classes);
const one = (a: any, label: any = {}) => read([{ name: 'Vehicle', attributes: [a], ...label }]);

const again = readCvat(toCvat(classes), classes);
check('chép ra rồi dán lại thì không đổi gì', !again.errors.length && !again.plans.length && !again.ignored.length, again);
check('lưu lại không sửa thì giữ đúng dữ liệu', JSON.stringify(toAttributes(classes[0].attributes.map(toRow))) === JSON.stringify([color, speed, { ...old, default: null }]), toAttributes(classes[0].attributes.map(toRow)));

const cvat = read([{ name: 'vehicle', id: 7, color: '#123456', type: 'rectangle', sublabels: [], attributes: [
  attr({ id: 3, values: ['white', 'red'], default_value: 'red' }),
  { id: 4, name: 'Brake light', input_type: 'checkbox', mutable: true, values: ['false'], default_value: 'false' },
  { name: 'Seats', input_type: 'number', mutable: false, values: ['1', '9', '1'], default_value: '4' },
  { name: 'Note', input_type: 'text', mutable: false, values: [''], default_value: '' }] }]);
const v = cvat.plans[0];
check('đọc JSON của CVAT', !cvat.errors.length && cvat.plans.length === 1 && v.added.length === 3 && v.changed.length === 1, cvat);
check('mặc định của số không phải là số thì bị từ chối', readCvat(JSON.stringify([{ name: 'Vehicle', attributes: [attr({ name: 'Seats', input_type: 'number', values: ['1', '9', '1'], default_value: 'abc' })] }]), classes).errors.length === 1);
check('giá trị đã lưu không mất', JSON.stringify(v?.attributes[0].options) === '["white","black","red"]' && v.attributes[0].default === 'red' && v.kept.some((e) => e.includes('black')), v);
check('thuộc tính không có trong JSON vẫn còn dùng', v?.attributes.find((a) => a.key === 'speed')?.active === true && v.kept.includes('Speed'), v?.kept);
check('kiểu số, ô tích và chữ', JSON.stringify(v?.attributes.slice(3).map((a) => [a.key, a.options, a.default])) === '[["brake_light",null,null],["seats",{"min":1,"max":9,"step":1},4],["note",null,null]]', v?.attributes.slice(3));
check('báo phần VAM không dùng', cvat.ignored.length === 2, cvat.ignored);

const has = (name: string, r: any, part: string) => check(name, r.errors.some((e: string) => e.includes(part)) && !r.plans.length, r);
has('JSON hỏng chỉ đúng dòng', readCvat('[\n  {"name": "Vehicle",}\n]', classes), 'line 2');
has('JSON thiếu đuôi', readCvat('[{"name": "Vehicle"', classes), 'line 1');
has('chuỗi rỗng', readCvat('', classes), 'not valid JSON');
has('không phải danh sách', read({ name: 'Vehicle' }), 'must be a list');
has('danh sách trống', read([]), 'empty');
has('lớp lạ', read([{ name: 'Tree', attributes: [] }]), 'not a class of this project');
has('skeleton', read([{ name: 'Vehicle', type: 'skeleton', attributes: [], sublabels: [] }]), 'no skeletons');
has('lớp lặp', read([{ name: 'Vehicle', attributes: [] }, { name: 'vehicle', attributes: [] }]), 'appears twice');
has('thuộc tính lặp', read([{ name: 'Vehicle', attributes: [attr(), attr({ name: 'color' })] }]), 'appears twice');
has('đổi kiểu', one(attr({ input_type: 'radio' })), 'already saved as Select');
has('đổi mutable', one(attr({ mutable: true })), 'already saved as');
has('kiểu lạ', one(attr({ name: 'New', input_type: 'date' })), 'input_type must be');
has('mặc định ngoài danh sách', one(attr({ default_value: 'blue' })), 'not one of the values');
has('giá trị lặp', one(attr({ name: 'New', values: ['a', ' a'], default_value: '' })), 'repeated');
has('khoảng số sai', one({ name: 'N', input_type: 'number', mutable: false, values: ['0', 'x', '1'] }), 'three numbers');
has('khoảng số ngược', one({ name: 'N', input_type: 'number', mutable: false, values: ['9', '1', '1'] }), 'minimum');
has('phần tử null', read([null]), 'Label 1');
has('thuộc tính null', one(null), 'must be an object');
check('gom đủ lỗi trong một lần', read([{ name: 'Tree', attributes: [] }, { name: 'Vehicle', attributes: [attr({ mutable: 1 }), attr({ name: '', values: [] })] }]).errors.length === 3, read([{ name: 'Tree', attributes: [] }, { name: 'Vehicle', attributes: [attr({ mutable: 1 }), attr({ name: '', values: [] })] }]).errors);
const mixed = read([{ name: 'Traffic sign', attributes: [attr()] }, { name: 'Tree', attributes: [] }]);
check('một lớp sai thì không lưu lớp nào', !mixed.plans.length && mixed.errors.length === 1, mixed);
const wider = one({ name: 'Speed', input_type: 'number', mutable: true, values: ['10', '80', '1'], default_value: '10' });
check('khoảng số chỉ nới', JSON.stringify(wider.plans[0]?.attributes.find((a) => a.key === 'speed').options) === '{"min":0,"max":80,"step":1}', wider);
const back = one({ name: 'old', input_type: 'text', mutable: false, values: ['x'] });
check('dùng lại thuộc tính đã ngừng', back.plans[0]?.attributes.find((a) => a.key === 'old').active === true && back.plans[0].added.length === 0, back);

const rows = [toRow({ name: 'A', type: 'select' }), toRow({ name: 'a', type: 'text' })];
check('báo lỗi theo từng hàng', Object.keys(problemsOf(rows)).length === 2, problemsOf(rows));
check('xem trước bỏ hàng chưa đủ', toPreview(rows).length === 1);

check('chưa đo khác với 0 giây', duration(null) === 'Not measured' && duration(0) === '0 s');
check('công đã bỏ chưa đo không thành 0 giây', discardedTime({ unmeasured: 2, total_ms: null }) === 'not measured' && discardedTime({ unmeasured: 1, total_ms: 3000 }) === '3 s of measured work, 1 not measured' && discardedTime({ unmeasured: 0, total_ms: 3000 }) === '3 s of measured work');
check('thời gian theo giây, phút, giờ', [1540, 59940, 59960, 61000, 3600000, 3725000].map(duration).join() === '1.5 s,59.9 s,1 min,1 min 1 s,1 h,1 h 2 min 5 s', [1540, 59940, 59960, 61000, 3600000, 3725000].map(duration));
check('nguồn từ gói ngoài giữ tên gốc', sourceName('ai_edited') === 'AI edited' && sourceName('waymo') === 'Imported: waymo');
const report = { valid: true, tasks: [{ source_task: 7, task_id: null, kind: 'box3d' }], labels: 2, masks: 0, errors: [] as any[], warnings: [{ task: 99, id: 'a17', track: 'xe-17', frame: 41, message: 'Both flags are true' }], unsupported: [{ task: 8, kind: 'lane', reason: 'Not yet' }] };
check('tóm tắt gói', summary(report) === '1 task (3D), 2 labels.', summary(report));
check('phần bị bỏ qua hiện trước cảnh báo', listsOf(report).map((l) => l.lines[0]).join('|') === 'Task 8, HD Map: Not yet|label a17, track xe-17, frame 41: Both flags are true', listsOf(report));
report.errors = Array.from({ length: 50 }, (_, n) => ({ task: 7, id: 'b' + n, message: 'x' }));
check('lỗi đứng đầu, chỉ hiện 20 dòng nhưng đếm đủ', listsOf(report)[0].total === 50 && listsOf(report)[0].lines.length === 20 && listsOf(report)[0].lines[0] === 'Task 7, label b0: x');

console.log(`Đạt ${passed}, hỏng ${failed.length}`);
if (failed.length) throw new Error(failed.join('\n'));
