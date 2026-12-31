// Kiểm tra hàm tự lưu dùng chung và phần nhớ cài đặt, với đồng hồ và cửa sổ giả
import assert from 'node:assert/strict';

let now = 1_000_000, tick: () => Promise<void> = async () => {}, stopped = false;
const heard: Record<string, (e: any) => void> = {};
const win: any = {
  addEventListener: (name: string, act: any) => (heard[name] = act),
  removeEventListener: (name: string) => delete heard[name],
  setInterval: (act: any) => ((tick = act), 1),
  clearInterval: () => (stopped = true),
};
const store: Record<string, string> = {};
Object.assign(globalThis, {
  window: win,
  localStorage: { getItem: (k: string) => store[k] ?? null, setItem: (k: string, v: string) => (store[k] = v) },
});
Date.now = () => now;

let count = 0;
function check(name: string, ok: boolean) {
  assert.ok(ok, name);
  count++;
}
async function pass(seconds: number) {
  for (let i = 0; i < seconds; i++) {
    now += 1000;
    await tick();
  }
}

async function main() {
  const { settings, merged, resetSettings, textOf, USUAL } = await import('../../vam/frontend/shared/settings');
  const { startAutosave, playing } = await import('../../vam/frontend/shared/autosave');
  check('mặc định bật, 1 phút', USUAL.autosave && USUAL.minutes === 1 && settings.minutes === 1);
  check('số phút ngoài khoảng được kéo về', merged({ minutes: 0 }).minutes === 1 && merged({ minutes: 999 }).minutes === 60);
  check('giá trị sai kiểu bị bỏ', merged({ minutes: '5', autosave: 'no', la: 1 }).minutes === 1 && merged({ autosave: 'no' }).autosave);
  check('dữ liệu hỏng không làm lỗi', merged(null).minutes === 1 && merged({ minutes: NaN }).minutes === 1);

  const now0 = { changed: false, busy: false, held: '', ok: true };
  const at = { ...now0 };
  let saves = 0;
  const said: string[] = [];
  const stop = startAutosave({
    changed: () => at.changed,
    busy: () => at.busy,
    held: () => at.held,
    save: async () => { saves++; if (at.ok) at.changed = false; },
    tell: (m) => said.push(m),
  });

  await pass(300);
  check('không có thay đổi thì không lưu', saves === 0);
  at.changed = true;
  await pass(60);
  check('chưa đủ một phút thì chưa lưu', saves === 0);
  await pass(1);
  check('đủ một phút thì lưu một lần', saves === 1);
  await pass(120);
  check('lưu xong thì thôi', saves === 1);

  Object.assign(at, { changed: true, ok: false });
  await pass(61);
  check('lần lưu hỏng', saves === 2);
  await pass(59);
  check('không gửi lại mỗi giây sau khi hỏng', saves === 2);
  await pass(1);
  check('thử lại sau một phút', saves === 3);
  at.ok = true;
  await pass(60);

  Object.assign(at, { changed: true, busy: true });
  saves = 0;
  await pass(200);
  check('đang vẽ dở thì chờ', saves === 0);
  at.busy = false;
  await pass(1);
  check('vẽ xong thì lưu ngay', saves === 1);

  at.changed = true;
  heard.pointerdown({});
  await pass(90);
  check('đang giữ chuột thì chờ', saves === 1);
  heard.blur({ target: {} });
  await pass(1);
  check('ô nhập mất con trỏ không tính là thả chuột', saves === 1);
  heard.pointerup({});
  await pass(1);
  check('thả chuột thì lưu', saves === 2);

  at.changed = true;
  await pass(50);
  let sent = 0;
  const field: any = {
    isConnected: true, closest: () => true, matches: () => true,
    dispatchEvent: () => { sent++; heard.change({ target: field }); return true; },
  };
  heard.input({ target: field });
  await pass(25);
  check('đang gõ thuộc tính thì chờ', saves === 2 && sent === 0);
  await pass(5);
  check('ngừng gõ 30 giây thì ghi nhận chữ rồi lưu', saves === 3 && sent === 1);
  at.changed = true;
  await pass(50);
  heard.input({ target: field });
  heard.change({ target: field });
  await pass(11);
  check('rời ô thì lưu đúng hạn', saves === 4);
  at.changed = true;
  heard.input({ target: { closest: () => null, matches: () => true } });
  await pass(61);
  check('gõ ở ô tìm kiếm không cản việc lưu', saves === 5);

  Object.assign(at, { changed: true, held: 'Click Save' });
  await pass(200);
  check('cần người dùng xác nhận thì không tự lưu, nhắc một lần', saves === 5 && said.length === 1);
  at.held = '';
  await pass(16);
  check('hết lý do thì lưu', saves === 6);

  settings.autosave = false;
  at.changed = true;
  await pass(600);
  check('tắt thì không lưu', saves === 6);
  check('cài đặt được nhớ', JSON.parse(store['vam-settings']).autosave === false);
  Object.assign(settings, { autosave: true, minutes: 5 });
  await pass(300);
  check('đổi thành 5 phút thì chưa lưu ở phút thứ 5', saves === 6);
  await pass(1);
  check('lưu sau 5 phút', saves === 7);
  check('bước nhảy, tốc độ sai thì về trong khoảng', merged({ step: 1 }).step === 2 && merged({ step: 1e9 }).step === 100 && merged({ speed: 'x' }).speed === 'Usual' && merged({ speed: 'Fast' }).speed === 'Fast');
  check('nội dung chữ giữ đúng thứ tự, bỏ mục lạ', merged({ text: ['size', 'la', 'id'] }).text.join() === 'id,size');
  check('bỏ hết chữ vẫn được nhớ', merged({ text: [] }).text.length === 0);
  const note: any = {
    definitions: [
      { key: 'door', name: 'Door open', type: 'checkbox', mutable: true, options: [], default: false, active: true },
      { key: 'type', name: 'Type', type: 'select', mutable: false, options: ['bus', 'car'], default: 'car', active: true },
      { key: 'old', name: 'Old', type: 'text', mutable: false, options: [], default: '', active: false },
    ],
    fixed: { type: 'bus', old: 'cũ' }, values: { door: true },
  };
  const parts = { id: 3, name: 'Vehicle', note, size: '10 × 20' };
  check('chữ mặc định là số và lớp', textOf(parts) === '#3  Vehicle');
  settings.text = ['id', 'class', 'attributes', 'size'];
  check('đủ bốn phần', textOf(parts) === '#3  Vehicle  Door open, bus  10 × 20');
  check('phần trống không để lại khoảng trắng', textOf({ name: 'Vehicle' }) === 'Vehicle');
  settings.text = [];
  check('không chọn gì thì không có chữ', textOf(parts) === '');
  resetSettings();
  check('Reset về mặc định và không đụng bản gốc', settings.minutes === 1 && settings.text.join() === 'id,class' && settings.text !== USUAL.text);
  Object.assign(settings, { autosave: true, minutes: 1 });
  at.changed = true;
  playing.value = true;
  const before = saves;
  await pass(200);
  check('đang phát thì không lưu', saves === before);
  playing.value = false;
  await pass(2);
  check('dừng phát thì lưu', saves === before + 1);
  await pass(1);
  at.changed = true;
  const typedBefore = sent;
  heard.input({ target: field, isComposing: true });
  await pass(70);
  check('đang ghép chữ thì không cắt ngang', sent === typedBefore);
  heard.compositionend({ target: field });
  await pass(31);
  check('ghép chữ xong thì tự lưu lại chạy', sent === typedBefore + 1);
  settings.autosave = false;
  const heardBefore = sent;
  heard.input({ target: field });
  await pass(60);
  check('tắt tự lưu thì không đụng ô đang gõ', sent === heardBefore);
  stop();
  check('dừng thì gỡ hết', stopped && !Object.keys(heard).length);
  console.log(`Đạt ${count}/${count}`);
}
main().catch((e) => { console.error(e.message); process.exit(1); });
