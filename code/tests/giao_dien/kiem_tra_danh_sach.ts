// Kiểm tra thứ tự việc, hạn làm, tiến độ, tìm kiếm và số trang. Chạy như kiem_tra_logic.ts, xem README.md.
import { ref } from 'vue';
import { dueOf, dueShort, found, progressText, usePages } from '../../vam/frontend/main/src/views/vam/lists';
import { byUrgency } from '../../vam/frontend/shared/work';
import { progressOf, setupSteps } from '../../vam/frontend/shared/flow';

let passed = 0;
const failed: string[] = [];
function check(name: string, ok: boolean, detail: any = '') {
  if (ok) passed++;
  else failed.push(name + ' ' + JSON.stringify(detail));
}
const order = (...tasks: any[]) => tasks.map((t, i) => ({ state: 'annotating', id: i + 1, ...t })).sort(byUrgency).map((t) => t.id).join();
check('việc bị trả về đứng trước cả việc gấp', order({ priority: 'high' }, { state: 'rework', priority: 'low' }) === '2,1');
check('ưu tiên rồi tới hạn, không hạn sau cùng', order({}, { due_on: '2027-02-01' }, { due_on: '2027-01-01' }, { priority: 'high' }, { priority: 'low', due_on: '2026-01-01' }) === '4,3,2,1,5');
check('máy chủ cũ không có hạn và ưu tiên thì giữ thứ tự', order({}, {}, {}) === '1,2,3');
check('việc xong và đã hủy ở cuối', order({ state: 'accepted', priority: 'high' }, { state: 'cancelled' }, {}) === '3,1,2');

const now = new Date(2026, 11, 31, 23, 59), due = (due_on: any, state = 'annotating') => dueOf({ due_on, state }, now);
check('hôm nay tới cuối ngày vẫn chưa trễ', due('2026-12-31')?.text === 'Due today' && due('2026-12-31')?.level === 'soon');
check('qua năm mới', due('2027-01-01')?.text === 'Due tomorrow' && due('2027-01-02')?.text === 'Due 02/01/2027');
check('trễ', due('2026-12-30')?.text === '1 day late' && due('2026-12-21')?.text === '10 days late' && due('2026-12-30')?.level === 'late');
check('xong, đã hủy hoặc không hạn thì không nhắc', !due('2026-01-01', 'accepted') && !due('2026-01-01', 'cancelled') && !due(null) && !due(undefined));

const short = (due_on: any, state = 'annotating') => dueShort({ due_on, state }, now);
check('cột Due', short('2026-12-31') === 'Today' && short('2027-01-01') === 'Tomorrow' && short('2027-01-02') === '02/01/2027' && short('2026-12-30') === '1 day late' && short(null) === '–' && short('2026-01-01', 'accepted') === '–', short('2027-01-02'));

const part = (edited_frames: number, objects: number) => progressText({ first_idx: 40, last_idx: 43, progress: { edited_frames, objects } });
check('tiến độ', part(2, 1) === '2 / 4 frames edited · 1 object' && part(4, 3) === '4 / 4 frames edited · 3 objects' && part(0, 0) === 'Not started' && progressText({}) === '', part(2, 1));
check('tìm không phân biệt dấu và hoa thường', found('  dự ÁN', 'Du an 1') && found('dang', 'Đang') && !found('x', 'abc'));

const items = ref(Array.from({ length: 45 }, (_, i) => i)), list = usePages(items);
check('trang đầu', list.pages.value === 3 && list.shown.value.length === 20 && list.range.value === '1–20 of 45', list.range.value);
list.wanted.value = 3;
check('trang cuối', list.shown.value.join() === '40,41,42,43,44' && list.range.value === '41–45 of 45');
items.value = items.value.slice(0, 5);
check('danh sách ngắn lại thì lùi về trang có thật', list.page.value === 1 && list.range.value === '5');

const tasks = [{ state: 'cancelled' }, { state: 'accepted' }];
check('việc đã hủy không tính vào tiến độ dự án', progressOf(tasks).total === 1 && progressOf(tasks).percent === 100);
check('chỉ còn việc đã hủy thì bước tạo việc chưa xong', !setupSteps([], { datasets: [], sequences: [] }, [tasks[0]])[2].done && setupSteps([], { datasets: [], sequences: [] }, tasks)[4].done);

console.log(`Đạt ${passed}, hỏng ${failed.length}`);
failed.forEach((f) => console.log('  ' + f));
if (failed.length) process.exit(1);
