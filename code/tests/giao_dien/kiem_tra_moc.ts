// Kiểm tra phím K rồi kéo hộp trước khi lưu, với phần lưu thật của trang 2D và 3D. Cách chạy: xem README.md cùng thư mục.
import * as THREE from 'three';
import Session2D from '../../vam/frontend/image-tool/src/businessNew/vam/VamSession';
import Session3D from '../../vam/frontend/pc-tool/src/vam/VamSession';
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
  session.dropped = new WeakMap();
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
  const move = (x: number) => (is3D ? box.position.setX(x) : (box.attrs.x = x));
  /** Như nút K trong VamTools */
  const key = () => {
    if (!box.userData.computed) session.drop(box);
    box.userData.computed = !box.userData.computed;
  };
  const sent = () => ops().map((e) => [e.op, ...(e.data?.keyframes ? e.data.keyframes.map((k: any) => `${k.frame}:${k.center?.[0] ?? k.x ?? JSON.stringify(k)}`) : [e.frame])].join(' '));
  return { session, box, move, key, sent };
}

[false, true].forEach((is3D) => {
  const name = is3D ? '3D' : '2D';
  let p = page(is3D);
  check(`${name}: chưa sửa thì không gửi gì`, !p.sent().length, p.sent());
  p.key();
  check(`${name}: bấm K thì bỏ mốc`, String(p.sent()) === 'remove_keyframe 5' && p.session.isComputed(p.box), p.sent());
  p.move(300);
  check(`${name}: bấm K rồi kéo thì gửi chỗ vừa kéo`, p.sent().length === 1 && /^update .*300/.test(p.sent()[0]) && !p.session.isComputed(p.box), p.sent());
  p.move(105);
  check(`${name}: hoàn tác lần kéo thì vẫn bỏ mốc`, String(p.sent()) === 'remove_keyframe 5', p.sent());
  p.key();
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
});
failed.forEach((e) => console.log('HỎNG', e));
console.log(`${passed}/${passed + failed.length} mục đạt`);
process.exit(failed.length ? 1 : 0);
