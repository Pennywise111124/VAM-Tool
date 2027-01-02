// Kiểm tra phím K rồi kéo hộp trước khi lưu, với phần lưu thật của trang 2D và 3D. Cách chạy: xem README.md cùng thư mục.
import * as THREE from 'three';
import Session2D from '../../vam/frontend/image-tool/src/businessNew/vam/VamSession';
import Session3D from '../../vam/frontend/pc-tool/src/vam/VamSession';
import Tools2D from '../../vam/frontend/image-tool/src/businessNew/vam/VamTools';
import Tools3D from '../../vam/frontend/pc-tool/src/vam/VamTools';
import { Box } from './trinh_ve_gia';

let passed = 0;
const failed: string[] = [];
function check(name: string, ok: boolean, detail: any = '') {
  if (ok) passed++;
  else failed.push(name + ' ' + JSON.stringify(detail));
}
const frames = [0, 5, 10].map((e) => ({ id: String(e), vamFrame: e, vamFile: { info: { width: 1000, height: 1000 } } }));
const type = { label: 'vehicle', name: 'Vehicle', attributes: [], kinds: ['box2d'] };

/** Một vật có mốc trên máy chủ ở cả ba khung, x bằng số khung cộng 100. isNew: máy chủ chưa biết vật này. */
function page(is3D: boolean, isNew = false) {
  const session: any = Object.create((is3D ? Session3D : Session2D).prototype);
  const objects = frames.map((frame) => {
    const object: any = Object.assign(new Box(), { className: 'rect', uuid: `a@${frame.id}`, frame });
    object.userData = { trackId: 'a', classId: '1', computed: false, occluded: false, outside: false, values: {} };
    if (is3D) Object.assign(object, { position: new THREE.Vector3(100 + frame.vamFrame, 0, 0), quaternion: new THREE.Quaternion(), scale: new THREE.Vector3(4, 2, 1) });
    else object.attrs = { x: 100 + frame.vamFrame, y: 10, width: 50, height: 40 };
    return object;
  });
  const of = (id: string) => objects.filter((e) => e.frame.id === id);
  session.editor = {
    state: { frames },
    dataManager: { getFrameObject: of },
    getUserData: (e: any) => e.userData,
    getObjectUserData: (e: any) => e.userData,
    getClassType: () => type,
  };
  session.homes = new Map();
  session.trackOfLabel = new Map();
  session.definitions = () => [];
  session.numberOf = (e: any) => e.vamFrame;
  session.frameOf = Object.fromEntries(frames.map((e) => [e.id, { frame: e.vamFrame }]));
  Object.defineProperty(session, 'boxMode', { value: 'interpolate' });
  session.labels = is3D ? [] : new Map();
  const ops = () => (is3D ? session.diff() : session.diff().ops) as any[];
  if (!isNew) {
    // Máy chủ giữ đúng những gì trang gửi khi tạo vật.
    const { id, data } = ops()[0];
    const label = { id, rev: 1, kind: is3D ? 'box3d' : 'box2d', track: 'a', classKey: 'vehicle', size: data.size, attributes: {}, single: false };
    if (is3D) session.labels = [{ ...label, keyframes: data.keyframes, computed: [], excluded: [] }];
    else {
      session.labels = new Map([[id, { ...label, keyframes: new Map(data.keyframes.map((e: any) => [e.frame, e])), computed: new Map(), excluded: new Set() }]]);
      session.trackOfLabel.set(id, 'a');
      objects.forEach((e) => (e.uuid = `${id}@${e.frame.id}`));
    }
  }
  const box = objects[1];
  /** Lịch sử lệnh: mỗi bước nhớ giá trị cũ như lệnh thật */
  const steps: { undo: () => void; redo: () => void }[][] = [];
  let at = 0;
  const run = (redo: () => void, undo: () => void, last?: any[]) => {
    redo();
    if (last) return last.push({ redo, undo });
    steps.length = at;
    steps.push([{ redo, undo }]);
    at++;
  };
  let group: any[] | undefined;
  const read = () => (is3D ? { position: box.position.clone() } : JSON.parse(JSON.stringify(box.attrs)));
  const write = (e: any) => (is3D ? (e.position && box.position.copy(e.position), e.rotation && box.quaternion.setFromEuler(e.rotation), e.scale && box.scale.copy(e.scale)) : Object.assign(box.attrs, JSON.parse(JSON.stringify(e))));
  session.markFrames = () => {};
  session.editor.pc = { render() {}, selection: [] };
  session.editor.getCurrentFrame = () => frames[1];
  session.editor.cmdManager = {
    withGroup(step: () => void) {
      group = [];
      step();
      steps.length = at;
      steps.push(group);
      at++;
      group = undefined;
    },
    execute(name: string, e: any) {
      if (name === 'update-transform') {
        const old = read();
        // Lệnh thật đọc lại dữ liệu mỗi lần làm lại.
        return run(() => write([e.transform || e.transforms].flat()[0]), () => write(old), group);
      }
      const old = Object.fromEntries(Object.keys(e.data).map((k) => [k, box.userData[k]]));
      run(() => Object.assign(box.userData, e.data), () => Object.assign(box.userData, old), group);
    },
  };
  const undo = (n = 1) => { while (n--) [...steps[--at]].reverse().forEach((e) => e.undo()); };
  const redo = (n = 1) => { while (n--) steps[at++].forEach((e) => e.redo()); };
  const tools: any = new (is3D ? Tools3D : Tools2D)(session.editor, session).of(box);
  tools.ready = () => true;
  const move = (x: number) =>
    session.editor.cmdManager.execute('update-transform', is3D ? { object: box, transform: { position: new THREE.Vector3(x, 0, 0) } } : { objects: box, transforms: { x } });
  const key = () => tools.toggleKeyframe();
  /** Máy chủ nhận lệnh bỏ mốc và tính ra hộp ở x, trang đặt hộp vào đó như refreshComputed() */
  const saved = (x: number) => {
    const label = is3D ? session.labels[0] : [...session.labels.values()][0];
    if (is3D) {
      label.computed = [{ ...label.keyframes[1], center: [x, 0, 0] }];
      label.keyframes = label.keyframes.filter((e: any) => e.frame !== 5);
    } else {
      label.computed = new Map([[5, { ...label.keyframes.get(5), x }]]);
      label.keyframes.delete(5);
    }
    write(is3D ? { position: new THREE.Vector3(x, 0, 0) } : { x });
    delete box.userData.dropped;
  };
  /** Máy chủ nhận hộp tự tính thành mốc, như sau khi lưu */
  const stored = () => {
    const label = is3D ? session.labels[0] : [...session.labels.values()][0];
    if (is3D) {
      label.keyframes.push(...label.computed);
      label.computed = [];
    } else {
      label.keyframes.set(5, label.computed.get(5));
      label.computed.delete(5);
    }
  };
  const x = () => (is3D ? box.position.x : box.attrs.x);
  const sent = () => ops().map((e) => [e.op, ...(e.data?.keyframes ? e.data.keyframes.map((k: any) => `${k.frame}:${k.center?.[0] ?? k.x ?? JSON.stringify(k)}`) : [e.frame])].join(' '));
  return { session, box, move, key, sent, undo, redo, saved, stored, x };
}

[false, true].forEach((is3D) => {
  const name = is3D ? '3D' : '2D';
  let p = page(is3D);
  check(`${name}: chưa sửa thì không gửi gì`, !p.sent().length, p.sent());
  p.key();
  check(`${name}: bấm K thì bỏ mốc`, String(p.sent()) === 'remove_keyframe 5' && p.session.isComputed(p.box), p.sent());
  p.move(300);
  check(`${name}: bấm K rồi kéo thì gửi chỗ vừa kéo`, p.sent().length === 1 && /^update .*300/.test(p.sent()[0]) && !p.session.isComputed(p.box), p.sent());
  p.undo();
  check(`${name}: hoàn tác lần kéo thì vẫn bỏ mốc`, String(p.sent()) === 'remove_keyframe 5', p.sent());
  p.undo();
  check(`${name}: hoàn tác K thì không gửi gì`, !p.sent().length, p.sent());

  p = page(is3D);
  p.move(300);
  p.key();
  check(`${name}: kéo rồi mới bấm K thì vẫn bỏ mốc`, String(p.sent()) === 'remove_keyframe 5', p.sent());
  p.move(400);
  check(`${name}: kéo, K, kéo nữa thì gửi chỗ cuối cùng`, p.sent().length === 1 && /^update .*400/.test(p.sent()[0]), p.sent());

  p = page(is3D, true);
  p.key();
  p.move(300);
  check(`${name}: vật chưa lưu lần nào, K rồi kéo vẫn giữ mốc`, p.sent().length === 1 && /5:.*300/.test(p.sent()[0]), p.sent());

  p = page(is3D);
  p.key();
  p.move(300);
  p.key();
  p.key();
  p.undo(2);
  check(`${name}: K, kéo, K, K rồi hoàn tác hai lần thì vẫn giữ chỗ vừa kéo`, p.sent().length === 1 && /^update .*300/.test(p.sent()[0]), p.sent());
  p.redo();
  p.redo();
  check(`${name}: làm lại hai lần thì bỏ mốc ở chỗ vừa kéo`, String(p.sent()) === 'remove_keyframe 5', p.sent());

  p = page(is3D);
  p.key();
  p.saved(140);
  check(`${name}: lưu xong K thì không còn gì để gửi`, !p.sent().length, p.sent());
  p.undo();
  check(`${name}: hoàn tác K sau khi lưu thì mốc về đúng chỗ cũ`, p.x() === 105 && p.sent().length === 1 && /^update .*105/.test(p.sent()[0]), [p.x(), p.sent()]);
  p.redo();
  check(`${name}: làm lại K sau khi lưu thì về chỗ máy chủ tính, không gửi gì`, !p.sent().length && p.x() === 140, [p.x(), p.sent()]);

  p = page(is3D);
  p.key();
  p.saved(140);
  p.key();
  p.move(300);
  p.key();
  check(`${name}: hộp tự tính, K, kéo, K thì về đúng chỗ máy chủ tính`, !p.sent().length && p.x() === 140, [p.x(), p.sent()]);
  p.undo();
  check(`${name}: hoàn tác K cuối thì trả lại chỗ vừa kéo`, p.x() === 300 && p.sent().length === 1 && /^update .*300/.test(p.sent()[0]), [p.x(), p.sent()]);

  p = page(is3D);
  p.key();
  p.saved(140);
  p.key();
  p.stored();
  p.undo();
  check(`${name}: đặt mốc bằng K, lưu rồi hoàn tác thì bỏ mốc`, String(p.sent()) === 'remove_keyframe 5', p.sent());
  p.move(300);
  check(`${name}: đặt mốc bằng K, lưu, hoàn tác rồi kéo thì giữ chỗ vừa kéo`, p.sent().length === 1 && /^update .*300/.test(p.sent()[0]), p.sent());
});
// Xe nằm gần thẳng đứng: đổi qua góc Euler bị làm tròn, không được coi là đã dịch.
{
  const p = page(true);
  p.key();
  p.saved(140);
  const turn = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, (89.99 * Math.PI) / 180, Math.PI / 2));
  p.session.labels[0].computed[0].rotation = [turn.w, turn.x, turn.y, turn.z];
  p.box.quaternion.copy(turn);
  p.key();
  p.move(300);
  p.key();
  check('3D: góc gần thẳng đứng, K, kéo, K thì không thành mốc', !p.sent().length && p.x() === 140, p.sent());
}
failed.forEach((e) => console.log('HỎNG', e));
console.log(`${passed}/${passed + failed.length} mục đạt`);
process.exit(failed.length ? 1 : 0);
