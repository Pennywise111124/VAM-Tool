"""Tạo đoạn giả lập 40-43 với hai xe a17, a18. Không dùng dữ liệu Waymo."""
import io, json, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw

OUT = sys.argv[1]
FRAMES = [40, 41, 42, 43]
W, H = 960, 600
FX, CX, CY = 600.0, 480.0, 300.0
R = np.array([[0, -1, 0], [0, 0, -1], [1, 0, 0]], float)
C = np.array([0.0, 0.0, 1.6])
T = np.eye(4); T[:3, :3] = R; T[:3, 3] = -R @ C
SIZE = {"a17": (4.4, 1.8, 1.5), "a18": (4.8, 2.0, 1.9)}


def pose(v, f):
    i = f - 40
    return {"a17": (12 + 0.8 * i, 2.5, 0.75, 0.10 * i), "a18": (18 - 0.5 * i, -3.0, 0.95, 0.35)}[v]


def corners(v, f):
    x, y, z, a = pose(v, f); l, w, h = SIZE[v]
    p = np.array([[sx * l / 2, sy * w / 2, sz * h / 2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    r = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    return p @ r.T + (x, y, z)


def project(p):
    c = p @ R.T + T[:3, 3]
    return np.stack([FX * c[:, 0] / c[:, 2] + CX, FX * c[:, 1] / c[:, 2] + CY], 1)


def cloud(f):
    g = np.random.default_rng(f)
    n = 16000
    r = g.uniform(3, 40, n); t = g.uniform(-np.pi, np.pi, n)
    pts = [np.stack([r * np.cos(t), r * np.sin(t), g.normal(0, .02, n)], 1)]
    for v in SIZE:
        x, y, z, a = pose(v, f); l, w, h = SIZE[v]
        u = g.uniform(-.5, .5, (3000, 3)); k = g.integers(0, 3, 3000)
        u[np.arange(3000), k] = np.sign(u[np.arange(3000), k]) * .5
        u *= (l, w, h)
        rot = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        pts.append(u @ rot.T + (x, y, z))
    p = np.concatenate(pts).astype("<f4")
    d = np.concatenate([p, np.full((len(p), 1), 40, "<f4")], 1).astype("<f4")
    head = (f"VERSION 0.7\nFIELDS x y z i\nSIZE 4 4 4 4\nTYPE F F F F\nCOUNT 1 1 1 1\nWIDTH {len(d)}\nHEIGHT 1\n"
            f"VIEWPOINT 0 0 0 1 0 0 0\nPOINTS {len(d)}\nDATA binary\n")
    return head.encode() + d.tobytes()


def jpg(im):
    b = io.BytesIO(); im.save(b, "JPEG", quality=95); return b.getvalue()


def cam_image(f):
    im = Image.new("RGB", (W, H), (150, 185, 215)); d = ImageDraw.Draw(im)
    d.rectangle((0, 300, W, H), fill=(95, 95, 95)); d.text((20, 20), f"SYNTHETIC frame {f} CAM0", fill="black")
    for v, col in (("a18", (60, 110, 200)), ("a17", (200, 60, 50))):
        q = project(corners(v, f))
        for face in ((4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (1, 3, 7, 5), (0, 1, 3, 2)):
            d.polygon([tuple(q[i]) for i in face], fill=col, outline="white")
        d.text(tuple(q.mean(0)), v, fill="white")
    return jpg(im)


# Hộp ảnh theo ví dụ tài liệu: a17 có x=96 ở khung 40 và x=100 ở khung 42, cỡ 80x60.
BOX2D = {"a17": {40: (96, 80, 80, 60), 42: (100, 80, 80, 60)}, "a18": {40: (300, 150, 100, 70), 42: (310, 150, 100, 70)}}


def front_image(f):
    im = Image.new("RGB", (640, 400), (170, 200, 220)); d = ImageDraw.Draw(im)
    d.rectangle((0, 230, 640, 400), fill=(100, 100, 100)); d.text((12, 12), f"SYNTHETIC frame {f} FRONT", fill="black")
    for v, col in (("a17", (200, 60, 50)), ("a18", (60, 110, 200))):
        b = BOX2D[v].get(f)
        if b is None and f == 41:
            b = tuple((p + q) / 2 for p, q in zip(BOX2D[v][40], BOX2D[v][42]))
        if b:
            x, y, w, h = b; d.rectangle((x, y, x + w, y + h), fill=col); d.text((x + 4, y + 4), v, fill="white")
    return jpg(im)


def pack(name, files):
    with zipfile.ZipFile(f"{OUT}/{name}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for p, b in files.items():
            i = zipfile.ZipInfo(f"{name}/{p}", (2026, 1, 1, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, b)


calib = [{"camera_internal": {"fx": FX, "fy": FX, "cx": CX, "cy": CY}, "width": W, "height": H,
          "camera_external": T.T.reshape(-1).tolist(), "rowMajor": False}]
pack("seg-s01-front", {f"image_0/{f}.jpg": front_image(f) for f in FRAMES})
fus = {}
for f in FRAMES:
    fus[f"camera_config/{f}.json"] = json.dumps(calib).encode()
    fus[f"camera_image_0/{f}.jpg"] = cam_image(f)
    fus[f"lidar_point_cloud_0/{f}.pcd"] = cloud(f)
pack("seg-s01-fusion", fus)
json.dump({"frames": [{"frame": f, "timestamp_us": 1000000 + 100000 * (f - 40)} for f in FRAMES],
           "box2d": BOX2D, "box3d": {v: {f: {"center": pose(v, f)[:3], "size": SIZE[v], "yaw": pose(v, f)[3]} for f in FRAMES} for v in SIZE}},
          open(f"{OUT}/segment.json", "w"), indent=1)
Image.open(io.BytesIO(cam_image(42))).save(f"{OUT}/preview_cam42.png")
print("ok")
