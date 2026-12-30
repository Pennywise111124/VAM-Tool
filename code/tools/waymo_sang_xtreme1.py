"""Chuyển một đoạn Waymo Perception v2 (Parquet) thành hai gói Xtreme1: ảnh FRONT và cảnh LiDAR kèm hiệu chuẩn.

Chạy: python waymo_sang_xtreme1.py <thư mục training hoặc validation> <mã đoạn> <thư mục ra, nằm ngoài repo> [--nam-camera]
Chỉ đo sai số chiếu hộp 3D lên ảnh, cả năm camera, không tạo gói: thay thư mục ra bằng --do-chieu
Giấy phép Waymo không cho chia sẻ lại, nên không đưa dữ liệu ra vào git.

Kết quả: front.zip, fusion.zip, doan.json (thời điểm, pose, thời gian chụp và hộp 3D gốc của từng khung), sai số chiếu in ra màn hình.
Ảnh giữ nguyên bản gốc. Trình vẽ của Xtreme1 chỉ chiếu theo lỗ kim. Muốn khớp với Waymo phải tính như hàm project() bên dưới.
"""
import json, os, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pyarrow.parquet as pq

FRONT, TOP = 1, 1
CAMERAS = {1: "FRONT", 2: "FRONT_LEFT", 3: "FRONT_RIGHT", 4: "SIDE_LEFT", 5: "SIDE_RIGHT"}  # camera_image_0 đến 4 trong fusion.zip
OPTICAL = np.array([[0, -1, 0, 0], [0, 0, -1, 0], [1, 0, 0, 0], [0, 0, 0, 1]], float)  # trục camera Waymo sang trục ảnh
HEAD = "VERSION 0.7\nFIELDS x y z i\nSIZE 4 4 4 4\nTYPE F F F F\nCOUNT 1 1 1 1\nWIDTH {0}\nHEIGHT 1\nVIEWPOINT 0 0 0 1 0 0 0\nPOINTS {0}\nDATA binary\n"
T, CAM, LAS = "key.frame_timestamp_micros", "key.camera_name", "key.laser_name"


def rows(root, part, segment, columns=None, groups=None, batch=16):
    """Đọc từng phần để không giữ cả tệp trong bộ nhớ."""
    for b in pq.ParquetFile(f"{root}/{part}/{segment}.parquet").iter_batches(batch, row_groups=groups, columns=columns, use_threads=False):
        yield from b.to_pylist() if part not in ("lidar", "lidar_pose") else _arrays(b)


def _arrays(b):
    names = b.schema.names
    for i in range(b.num_rows):
        yield {n: (b.column(j)[i].values.to_numpy(zero_copy_only=False) if hasattr(b.column(j)[i], "values") and b.column(j)[i].is_valid else b.column(j)[i].as_py()) for j, n in enumerate(names)}


def rotation(roll, pitch, yaw):
    cr, sr, cp, sp, cy, sy = np.cos(roll), np.sin(roll), np.cos(pitch), np.sin(pitch), np.cos(yaw), np.sin(yaw)
    return np.stack([np.stack([cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr], -1), np.stack([sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr], -1), np.stack([-sp, cp * sr, cp * cr], -1)], -2)


def points(image, calibration, pixel_pose, vehicle):
    """Ảnh khoảng cách sang điểm trong hệ xe. LiDAR nóc có pose riêng cho từng điểm ảnh vì xe chạy khi đang quét."""
    h, w = image.shape[:2]; ext = calibration["ext"]; inc = calibration["inc"]
    inc = np.asarray(inc) if inc is not None and len(inc) else (np.arange(h) + .5) / h * (calibration["max"] - calibration["min"]) + calibration["min"]
    inc = inc[::-1][:, None]; az = ((w - np.arange(w) - .5) / w * 2 - 1) * np.pi - np.arctan2(ext[1, 0], ext[0, 0])
    r = image[..., 0]; keep = r > 0
    p = np.stack([r * np.cos(inc) * np.cos(az), r * np.cos(inc) * np.sin(az), r * np.sin(inc)], -1)[keep] @ ext[:3, :3].T + ext[:3, 3]
    if pixel_pose is not None:
        q = pixel_pose[keep].astype(float); world = np.einsum("nij,nj->ni", rotation(*q[:, :3].T), p) + q[:, 3:]
        p = (world - vehicle[:3, 3]) @ vehicle[:3, :3]
    return np.column_stack([p, image[..., 1][keep]]).astype("<f4")


def clouds(job):
    """Một nhóm dòng của tệp LiDAR. Trả về điểm theo từng cặp (khung, cảm biến)."""
    root, segment, group, calib, poses, out = job; wanted = {r[T] for r in rows(root, "lidar", segment, [T], [group], 256)}
    pixel = {}
    for r in rows(root, "lidar_pose", segment, [T, LAS, "[LiDARPoseComponent].range_image_return1.values", "[LiDARPoseComponent].range_image_return1.shape"], batch=4):
        if r[T] in wanted: pixel[r[T]] = r["[LiDARPoseComponent].range_image_return1.values"].reshape(r["[LiDARPoseComponent].range_image_return1.shape"]).copy()
    counts = {}
    for r in rows(root, "lidar", segment, None, [group], 4):
        t, sensor = r[T], r[LAS]; both = []
        for k in ("1", "2"):
            v = r[f"[LiDARComponent].range_image_return{k}.values"]
            if v is not None and len(v): both.append(points(v.reshape(r[f"[LiDARComponent].range_image_return{k}.shape"]), calib[sensor], pixel[t] if sensor == TOP else None, poses[t]))
        p = np.concatenate(both); p.tofile(f"{out}/{t}-{sensor}.bin"); counts[f"{t}-{sensor}"] = len(p)
    return counts


def corners(b):
    c = "[LiDARBoxComponent].box."; s = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * [b[c + f"size.{k}"] for k in "xyz"]
    return s @ rotation(0, 0, b[c + "heading"]).T + [b[c + f"center.{k}"] for k in "xyz"]


def reach(k):
    """Bán kính lớn nhất mà công thức méo còn dùng được. Xa hơn nữa công thức gập ngược, điểm ngoài ảnh bị kéo vào trong."""
    r = np.linspace(0, 3, 3001); folded = 1 + 3 * k[0] * r ** 2 + 5 * k[1] * r ** 4 + 7 * k[2] * r ** 6 <= 0
    return r[folded.argmax()] if folded.any() else r[-1]


def camera(k):
    """Hiệu chuẩn của một camera, từ một dòng camera_calibration."""
    c = "[CameraCalibrationComponent]."; get = lambda *names: [k[c + f"intrinsic.{n}"] for n in names]
    return {"f": np.array(get("f_u", "f_v")), "c": np.array(get("c_u", "c_v")), "méo": get("k1", "k2", "p1", "p2", "k3"), "tia xa": reach(get("k1", "k2", "k3")), "size": np.array([k[c + "width"], k[c + "height"]]),
            "to_image": OPTICAL @ np.linalg.inv(np.array(k[c + "extrinsic.transform"]).reshape(4, 4)), "chiều đọc": k[c + "rolling_shutter_direction"]}


SHOT = [f"[CameraImageComponent].{n}" for n in ["pose_timestamp"] + [f"velocity.{k}_velocity.{a}" for k in ("linear", "angular") for a in "xyz"] + [f"rolling_shutter_params.{n}" for n in ("shutter", "camera_trigger_time", "camera_readout_done_time")] + ["pose.transform"]]


def shot(r):
    """Lúc chụp: tư thế xe và mốc của nó, vận tốc xe, thời điểm giữa phơi sáng của cột đầu và thời gian đọc hết ảnh."""
    v = [float(r[n]) for n in SHOT[:-1]]; return {"pose": np.array(r[SHOT[-1]]).reshape(4, 4), "ref": v[0], "linear": v[1:4], "angular": v[4:7], "start": v[8] + v[7] / 2, "readout": v[9] - v[8] - v[7]}


def box_time(center):
    """Giây tính từ mốc khung đến lúc tia LiDAR nóc quét qua vật. LiDAR quay một vòng 0,1 giây, qua hướng trước xe ở khoảng 0,05 giây.

    Con số 0,05 được dò từ dữ liệu, Waymo không công bố. Hộp 3D ghi vị trí vật tại lúc này, không phải tại mốc khung.
    """
    return .05 - np.arctan2(center[1], center[0]) / (2 * np.pi) * .1


def project(points, cam, pose=None, velocity=None, when=None, taken=None):
    """Chiếu điểm trong hệ xe lên ảnh gốc. Trả về pixel, hoặc None nếu có điểm nằm sau camera.

    Chỉ truyền points và cam: lỗ kim, giống trình vẽ của Xtreme1. Truyền đủ pose, vận tốc vật trong hệ thế giới (m/s), when = shot(...) và
    taken = mốc khung (giây) + box_time(tâm hộp): thêm méo ống kính và bù chuyển động của xe, của vật. Camera đọc ảnh theo từng cột nên mỗi điểm có thời điểm chụp riêng, phải lặp vài lần mới hội tụ.
    """
    delay = np.zeros(len(points)); turn = np.zeros((len(points), 3)); drift = np.zeros(3)
    if when is not None:
        points = points + pose[:3, :3].T @ np.asarray(velocity, float) * (when["ref"] - taken)
        to_vehicle = when["pose"][:3, :3].T; points = (points @ pose[:3, :3].T + pose[:3, 3] - when["pose"][:3, 3]) @ when["pose"][:3, :3]; drift = to_vehicle @ (np.asarray(velocity, float) - when["linear"]); turn = -np.cross(to_vehicle @ np.asarray(when["angular"]), points)
    for _ in range(1 if when is None else 6):
        q = (points + delay[:, None] * (drift + turn)) @ cam["to_image"][:3, :3].T + cam["to_image"][:3, 3]
        if (q[:, 2] <= .1).any(): return None
        x, y = (q[:, :2] / q[:, 2:]).T
        if when is not None:
            k1, k2, p1, p2, k3 = cam["méo"]; far = np.maximum(np.hypot(x, y) / cam["tia xa"], 1); x, y = x / far, y / far; r2 = x * x + y * y; f = 1 + r2 * (k1 + r2 * (k2 + r2 * k3))
            x, y = x * f + 2 * p1 * x * y + p2 * (r2 + 2 * x * x), y * f + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y; x, y = x * far, y * far
        pixel = np.column_stack([x, y]) * cam["f"] + cam["c"]
        if when is not None:  # chiều đọc: 1 trên xuống, 2 trái sang phải, 3 dưới lên, 4 phải sang trái
            axis = 0 if cam["chiều đọc"] in (2, 4) else 1; part = np.clip(pixel[:, axis] / cam["size"][axis], 0, 1)
            delay = when["start"] - when["ref"] + when["readout"] * (1 - part if cam["chiều đọc"] in (3, 4) else part)
    return pixel


def measure(boxes, truth, cams, poses, shots):
    """TC-24: cạnh lệch nhất của từng hộp so với hộp chiếu của Waymo, cùng hệ ảnh gốc."""
    errors = {}
    for r in boxes:
        for n, cam in cams.items():
            want = truth.get((r[T], n, r["key.laser_object_id"]))
            if want is None: continue
            speed = [r[f"[LiDARBoxComponent].speed.{a}"] or 0 for a in "xyz"]; clip = lambda q: np.clip(q, 0, [*cam["size"], *cam["size"]])
            for name, args in {"lỗ kim": (), "đủ mô hình camera": (poses[r[T]], speed, shots[r[T], n], r[T] / 1e6 + box_time([r[f"[LiDARBoxComponent].box.center.{a}"] for a in "xy"]))}.items():
                q = project(corners(r), cam, *args)
                if q is not None: errors.setdefault((n, name), []).append(np.abs(clip([*q.min(0), *q.max(0)]) - clip(want)).max())
    for (n, name), e in sorted(errors.items()): print(f"{CAMERAS[n]}, {name}: {len(e)} hộp, trung vị {np.median(e):.2f} px, p95 {np.percentile(e, 95):.2f} px")
    for name in ("lỗ kim", "đủ mô hình camera"): e = np.concatenate([v for (n, m), v in errors.items() if m == name]); print(f"Gộp, {name}: {len(e)} hộp, trung vị {np.median(e):.2f} px, p95 {np.percentile(e, 95):.2f} px")


def main(root, segment, out, many=False):
    one = lambda p, columns=None: list(rows(root, p, segment, columns)); boxes = one("lidar_box")
    poses = {r[T]: np.array(r["[VehiclePoseComponent].world_from_vehicle.transform"]).reshape(4, 4) for r in one("vehicle_pose")}; stamps = sorted(poses)
    cams = {r[CAM]: camera(r) for r in one("camera_calibration")}; shots = {(r[T], r[CAM]): shot(r) for r in one("camera_image", [T, CAM, *SHOT])}
    b = "[ProjectedLiDARBoxComponent].box."; truth = {(r[T], r[CAM], r["key.laser_object_id"]): [r[b + "center.x"] - r[b + "size.x"] / 2, r[b + "center.y"] - r[b + "size.y"] / 2, r[b + "center.x"] + r[b + "size.x"] / 2, r[b + "center.y"] + r[b + "size.y"] / 2] for r in one("projected_lidar_box")}
    if out == "--do-chieu": return measure(boxes, truth, cams, poses, shots)
    os.makedirs(f"{out}/tam", exist_ok=True); used = sorted(cams) if many else [FRONT]
    c = "[LiDARCalibrationComponent]."; calib = {r[LAS]: {"ext": np.array(r[c + "extrinsic.transform"]).reshape(4, 4), "inc": r[c + "beam_inclination.values"], "min": r[c + "beam_inclination.min"], "max": r[c + "beam_inclination.max"]} for r in one("lidar_calibration")}
    config = json.dumps([{"camera_internal": dict(zip(("fx", "fy", "cx", "cy"), [*cams[n]["f"], *cams[n]["c"]])), "width": int(cams[n]["size"][0]), "height": int(cams[n]["size"][1]),
                          "camera_external": cams[n]["to_image"].T.reshape(-1).tolist(), "rowMajor": False} for n in used])
    groups = pq.ParquetFile(f"{root}/lidar/{segment}.parquet").num_row_groups; counts = {}
    with ProcessPoolExecutor(min(4, groups)) as pool:
        for part in pool.map(clouds, [(root, segment, g, calib, poses, f"{out}/tam") for g in range(groups)]): counts |= part
    image = "[CameraImageComponent].image"; seen = set()
    with zipfile.ZipFile(f"{out}/front.zip", "w") as front, zipfile.ZipFile(f"{out}/fusion.zip", "w") as fusion:  # ảnh và điểm nén thêm không đáng
        for r in rows(root, "camera_image", segment, [T, CAM, image], batch=8):
            i = stamps.index(r[T])
            if r[CAM] in used: seen.add((i, r[CAM])); fusion.writestr(f"fusion/camera_image_{r[CAM] - 1}/{i}.jpg", r[image])
            if r[CAM] == FRONT: front.writestr(f"front/image_0/{i}.jpg", r[image])
        for i, t in enumerate(stamps):
            files = [f"{out}/tam/{t}-{s}.bin" for s in sorted(calib) if f"{t}-{s}" in counts]; data = b"".join(open(f, "rb").read() for f in files)
            fusion.writestr(f"fusion/lidar_point_cloud_0/{i}.pcd", HEAD.format(len(data) // 16).encode() + data); fusion.writestr(f"fusion/camera_config/{i}.json", config)
            for f in files: os.remove(f)
    os.rmdir(f"{out}/tam")
    b = "[LiDARBoxComponent].box."
    json.dump({"segment": segment, "frames": [{"idx": i, "timestamp_us": t, "pose": poses[t].tolist(), "shots": {CAMERAS[n]: {**shots[t, n], "pose": shots[t, n]["pose"].tolist()} for n in used if (t, n) in shots}, "points": sum(n for key, n in counts.items() if key.startswith(f"{t}-"))} for i, t in enumerate(stamps)],
               "boxes": [{"idx": stamps.index(r[T]), "id": r["key.laser_object_id"], "type": r["[LiDARBoxComponent].type"], "center": [r[b + f"center.{a}"] for a in "xyz"], "size": [r[b + f"size.{a}"] for a in "xyz"], "heading": r[b + "heading"], "points": r["[LiDARBoxComponent].num_lidar_points_in_box"]} for r in boxes]}, open(f"{out}/doan.json", "w"))
    print(f"khung {len(stamps)}, ảnh {len(seen)}, tệp điểm {len(counts)} trên {len(stamps) * len(calib)}, điểm mỗi khung trung bình {sum(counts.values()) // len(stamps)}, hộp 3D {len(boxes)}")
    measure(boxes, truth, {n: cams[n] for n in used}, poses, shots)


if __name__ == "__main__":
    main(*sys.argv[1:4], many="--nam-camera" in sys.argv[4:])
