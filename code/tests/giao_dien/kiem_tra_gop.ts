// Kiểm tra nút gộp và nút tách vật của trang 2D và 3D với hộp tự tính vừa bị kéo. Cách chạy: xem README.md cùng thư mục.
import Tools2D from '../../vam/frontend/image-tool/src/businessNew/vam/VamTools';
import Tools3D from '../../vam/frontend/pc-tool/src/vam/VamTools';
import { Box } from './trinh_ve_gia';

let passed = 0;
const failed: string[] = [];
function check(name: string, ok: boolean, detail: any = '') {
  if (ok) passed++;
  else failed.push(name + ' ' + JSON.stringify(detail));
}
(globalThis as any).window = { dispatchEvent() {} };
(globalThis as any).CustomEvent = class {};

/** Hộp ở một khung. from là chỗ máy chủ tính ra, chỉ có ở hộp tự tính, x là chỗ đang đứng. */
interface IBox { track: string; frame: number; x: number; from?: number; outside?: boolean }

function page(is3D: boolean, boxes: IBox[], chosen: string, now = 0) {
  const messages: string[] = [];
  const frames = [0, 5, 10, 15].map((e) => ({ id: String(e), vamFrame: e }));
  const onFrame = new Map<string, any[]>(frames.map((e) => [e.id, []]));
  boxes.forEach(({ track, frame, x, from, outside }) => {
    const object: any = Object.assign(new Box(), { className: 'rect', x, from, uuid: `${track}@${frame}` });
    object.userData = { trackId: track, trackName: track, classId: '1', computed: from !== undefined, outside: !!outside, single: false };
    onFrame.get(String(frame))!.push(object);
  });
  const all = () => [...onFrame.values()].flat();
  const selected = all().filter((e) => e.userData.trackId === chosen).slice(0, 1);
  const editor: any = {
    state: { frames },
    bsState: { doing: {} },
    selection: selected,
    pc: { selection: selected, render() {} },
    dataManager: { getFrameObject: (id: string) => onFrame.get(id) },
    getCurrentFrame: () => frames.find((e) => e.vamFrame === now),
    createTrackId: () => 'moi',
    getId: () => '9',
    getUserData: (e: any) => e.userData,
    getObjectUserData: (e: any) => e.userData,
    getClassType: () => undefined,
    showMsg: (_: string, text: string) => messages.push(text),
    cmdManager: {
      withGroup: (step: () => void) => step(),
      execute(name: string, data: any) {
        if (name === 'add-track') return;
        if (name !== 'delete-object') return data.objects.forEach((e: any) => Object.assign(e.userData, data.data));
        [data].flat().forEach(({ objects, frame }) => onFrame.set(frame.id, onFrame.get(frame.id)!.filter((e) => !objects.includes(e))));
      },
    },
  };
  const session: any = {
    state: { editing: true },
    canSave: true,
    numberOf: (e: any) => e.vamFrame,
    markFrames() {},
    // Vật khác nhận hộp thì máy chủ không còn biết chỗ cũ, chỉ còn chỗ đã nhớ trong dropped.
    origin: (e: any) => e.userData.dropped ?? (e.userData.trackId === e.uuid.split('@')[0] ? e.from : undefined),
    isComputed(e: any) {
      if (e.x < 0) throw new Error('is outside the image');
      const origin = session.origin(e);
      return e.userData.computed && (origin === undefined || e.x === origin);
    },
  };
  const tools: any = is3D ? new Tools3D(editor, session) : new Tools2D(editor, session);
  const at = (frame: number) => onFrame.get(String(frame))!.map((e) => ({ x: e.x, track: e.userData.trackId, computed: session.isComputed(e) }));
  const drag = (frame: number, x: number) => (onFrame.get(String(frame))![0].x = x);
  return { tools, at, messages, drag };
}

[false, true].forEach((is3D) => {
  const name = is3D ? '3D' : '2D';
  const a = (frame: number, more = {}): IBox => ({ track: 'a', frame, x: frame, ...more });
  const b = (frame: number, more = {}): IBox => ({ track: 'b', frame, x: 100 + frame, ...more });

  let p = page(is3D, [a(0), a(10, { x: 77, from: 10 }), b(10)], 'a');
  check(`${name}: hộp vừa kéo trùng khung thì từ chối gộp`, p.tools.merge('b') === false && p.at(10).length === 2 && p.messages.join().includes('frames 10'), [p.at(10), p.messages]);

  p = page(is3D, [a(0), a(10, { from: 10 }), b(10)], 'a');
  check(`${name}: hộp tự tính chưa ai sửa vẫn nhường chỗ`, p.tools.merge('b') && String(p.at(10).map((e) => [e.x, e.track, e.computed])) === '110,a,false', p.at(10));

  p = page(is3D, [a(0), a(5, { from: 5 }), a(10, { from: 10 }), b(5), b(10, { x: 88, from: 110 })], 'a');
  check(`${name}: hộp vừa kéo của vật kia được giữ thành mốc`, p.tools.merge('b') && String(p.at(10).map((e) => [e.x, e.track, e.computed])) === '88,a,false', p.at(10));

  p = page(is3D, [a(10), b(0), b(5, { x: 66, from: 105 })], 'a');
  check(`${name}: giữ hộp vừa kéo ở khung vật đang chọn chưa có`, p.tools.merge('b') && String(p.at(5).map((e) => [e.x, e.track, e.computed])) === '66,a,false', p.at(5));

  p = page(is3D, [a(0), a(5, { x: 55, from: 5 }), a(10, { from: 10 }), b(15)], 'a');
  check(`${name}: hộp vừa kéo của vật đang chọn vẫn là mốc, hộp khác vẫn tự tính`, p.tools.merge('b') && p.at(5)[0].x === 55 && p.at(5)[0].computed === false && p.at(10)[0].computed === true, [p.at(5), p.at(10)]);

  p = page(is3D, [a(0), b(5, { from: 105 }), b(10)], 'a');
  const gop = p.tools.merge('b');
  const truoc = p.at(5)[0];
  p.drag(5, 66);
  check(`${name}: gộp rồi mới kéo hộp tự tính của vật kia thì giữ chỗ vừa kéo`, gop && truoc.computed && !p.at(5)[0].computed, [truoc, p.at(5)]);

  p = page(is3D, [a(0), a(5, { from: 5 }), a(10, { x: 77, from: 10 }), a(15, { from: 15 })], 'a', 5);
  p.tools.split();
  const now = [0, 5, 10, 15].map((e) => p.at(e).map((o) => [o.track, o.computed]).join());
  check(`${name}: tách vật giữ hộp vừa kéo ở khung sau thành mốc, hộp khác vẫn tự tính`, String(now) === 'a,false,moi,false,moi,false,moi,true', now);
});

const p = page(false, [{ track: 'a', frame: 0, x: 0 }, { track: 'a', frame: 10, x: -5, from: 10 }, { track: 'b', frame: 10, x: 110 }], 'a');
check('2D: hộp kéo ra ngoài ảnh được coi là đã sửa, không làm hỏng danh sách gộp', p.tools.problem('merge', 'b').includes('frames 10'));

failed.forEach((e) => console.log('HỎNG', e));
console.log(`${passed}/${passed + failed.length} mục đạt`);
process.exit(failed.length ? 1 : 0);
