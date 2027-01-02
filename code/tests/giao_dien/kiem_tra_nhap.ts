// Kiểm tra chữ góp ý chưa gửi được giữ riêng cho từng người trên cùng một tab. Cách chạy: xem README.md cùng thư mục.
import { nextTick, ref } from 'vue';
import { keepDraft } from '../../vam/frontend/shared/draft';
import { setVamToken, vamUser } from '../../vam/frontend/shared/vam';

let passed = 0;
const failed: string[] = [];
function check(name: string, ok: boolean, detail: any = '') {
  if (ok) passed++;
  else failed.push(name + ' ' + JSON.stringify(detail));
}
const kept = new Map<string, string>();
(globalThis as any).sessionStorage = { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => kept.set(k, v) };
/** Token giả, chỉ có phần mã người dùng */
const signIn = (id: string) => setVamToken(`Bearer x.${Buffer.from(JSON.stringify({ sub: id, jti: '>>>???' })).toString('base64url')}.x`);
function open() {
  const text = ref('');
  keepDraft('vam-review-12', text);
  return text;
}

(async () => {
  signIn('5');
  check('đọc mã người dùng trong token', vamUser() === '5', vamUser());
  open().value = 'của người 5';
  await nextTick();
  check('tải lại trang vẫn còn chữ', open().value === 'của người 5');
  signIn('6');
  const other = open();
  check('người khác không thấy', other.value === '', other.value);
  other.value = 'của người 6';
  await nextTick();
  signIn('5');
  check('người đầu quay lại vẫn còn chữ của mình', open().value === 'của người 5');
  const before = kept.size;
  setVamToken('hỏng');
  open().value = 'không rõ của ai';
  await nextTick();
  check('không biết là ai thì không giữ', kept.size === before && open().value === '');
  failed.forEach((e) => console.log('HỎNG', e));
  console.log(`${passed}/${passed + failed.length} mục đạt`);
  process.exit(failed.length ? 1 : 0);
})();
