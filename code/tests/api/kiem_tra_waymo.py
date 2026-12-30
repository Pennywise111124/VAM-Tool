"""Nạp một đoạn Waymo thật vào dự án mới và lưu hộp 3D gốc qua API.

Chạy: python kiem_tra_waymo.py <địa chỉ> <container MySQL> <tệp trạng thái> <thư mục do waymo_sang_xtreme1.py tạo> [<dataset ảnh> <dataset LiDAR> đã nạp, chưa gắn dự án]
Nạp 199 khung mất khoảng 3 phút. Lần sau có thể đưa mã hai dataset để bỏ qua bước này.
Dữ liệu Waymo phải ở ngoài repo. Kết quả in ra chỉ có số đếm, không có ảnh hay điểm.
"""
import struct, zipfile
import numpy as np
from chung import *

D = sys.argv[4]; doc = json.load(open(f"{D}/doan.json")); N = len(doc["frames"]); M, A = login("quanly"), login("gan"); run = uuid.uuid4().hex[:6]; OLD = [int(x) for x in sys.argv[5:7]] or [None, None]
timed = lambda f, *a, **k: (lambda t: (f(*a, **k), round(time.time() - t, 1)))(time.time())

print("-- Điểm LiDAR đã chuyển"); z = zipfile.ZipFile(f"{D}/fusion.zip"); gaps, some = [], [f for f in range(0, N, max(1, N // 12))]
for i in some:
    b = z.read(f"fusion/lidar_point_cloud_0/{i}.pcd"); p = np.frombuffer(b[b.index(b"DATA binary\n") + 12:], "<f4").reshape(-1, 4)[:, :3].astype(float)
    if i == some[0]: check("Số điểm trong tệp khớp số đã ghi", len(p) == doc["frames"][i]["points"], len(p))
    for x in doc["boxes"]:
        if x["idx"] == i and x["points"] >= 50:
            q = p - x["center"]; c, s = np.cos(x["heading"]), np.sin(x["heading"]); q = np.stack([q[:, 0] * c + q[:, 1] * s, q[:, 1] * c - q[:, 0] * s, q[:, 2]], 1)
            gaps.append(abs(int((np.abs(q) <= np.array(x["size"]) / 2).all(1).sum()) - x["points"]) / x["points"])
# Waymo không nêu cách đếm điểm sát mặt hộp nên không đòi bằng nhau. Sai trục hay sai pose thì lệch hàng chục phần trăm.
check("Số điểm nằm trong hộp gần số Waymo ghi, lệch trung vị dưới 5%", np.median(gaps) < .05, f"{len(gaps)} hộp, trung vị {np.median(gaps):.2%}, p95 {np.percentile(gaps, 95):.2%}")

print("-- Nạp đoạn")


def upload(kind, name, ds=None):
    status = "PARSE_COMPLETED"
    if ds is None: ds, status = send(kind, name)
    call("POST", "/datasetClass/create", {"datasetId": ds, "name": "vehicle", "color": "#f39c12", "toolType": "CUBOID" if "FUSION" in kind else "BOUNDING_BOX", "toolTypeOptions": {}, "attributes": []}, M)
    c = good("GET", f"/datasetClass/findAll/{ds}", tok=M)[0]["id"]; ids = {}
    for page in range(1, N // 100 + 2): ids |= {int(i["name"]): i["id"] for i in good("GET", f"/data/findByPage?pageNo={page}&pageSize=100&datasetId={ds}", tok=M)["list"]}
    return ds, c, ids, status


def send(kind, name):
    ds = good("POST", "/dataset/create", {"name": f"k07-waymo-{name}-{run}", "type": kind}, M)["id"]; pre = good("GET", f"/data/generatePresignedUrl?fileName={name}.zip&datasetId={ds}", tok=M)
    with open(f"{D}/{name}.zip", "rb") as f, op.open(urllib.request.Request(pre["presignedUrl"], data=f, method="PUT", headers={"Content-Length": str(__import__("os").path.getsize(f.name))}), timeout=300) as r: assert r.status == 200
    ser = good("POST", "/data/upload", {"fileUrl": pre["accessUrl"], "datasetId": ds, "source": "LOCAL", "dataFormat": "XTREME1"}, M)
    for _ in range(300):
        r = good("GET", f"/data/findUploadRecordBySerialNumbers?serialNumbers={ser}", tok=M)
        if r and r[0]["status"] in ("PARSE_COMPLETED", "FAILED"): break
        time.sleep(1)
    return ds, r[0]["status"]


with ThreadPoolExecutor(2) as ex: ((img, ci, ii, si), ti), ((fus, cf, fi, sf), tf) = ex.map(lambda a: timed(upload, *a), (("IMAGE", "front", OLD[0]), ("LIDAR_FUSION", "fusion", OLD[1])))
check("Xtreme1 nhận đủ khung của cả hai gói", (si, sf) == ("PARSE_COMPLETED",) * 2 and sorted(ii) == sorted(fi) == list(range(N)), f"{len(ii)} ảnh trong {ti} giây, {len(fi)} cảnh LiDAR trong {tf} giây")
pid = project(M, f"Dự án Waymo A {run}")
for ds, c in ((img, ci), (fus, cf)): good("POST", f"/vam/v1/projects/{pid}/datasets", {"dataset_id": ds, "source_version": "waymo-2.0", "classes": [{"class_id": c, "key": "vehicle"}]}, M)
files = {}
for r in sql(f"SELECT j.data_id, f.id, f.path FROM file f JOIN (SELECT d.id data_id, x.n, JSON_EXTRACT(d.content, CONCAT('$[',x.n,'].files[0].fileId')) fid FROM data d JOIN (SELECT 0 n UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5 UNION SELECT 6 UNION SELECT 7) x WHERE d.dataset_id={fus}) j ON j.fid=f.id;").split("\n"):
    d, f, path = r.split("\t"); files.setdefault(int(d), {})["cloud" if "point_cloud" in path else "calibration" if "camera_config" in path else path.split("/")[-2]] = int(f)
cams = list(doc["frames"][0]["shots"]); names = ("FRONT", "FRONT_LEFT", "FRONT_RIGHT", "SIDE_LEFT", "SIDE_RIGHT")  # ảnh FRONT lấy từ gói ảnh, camera khác từ gói LiDAR
frames = [{"idx": f["idx"], "timestamp_us": f["timestamp_us"], "pose": {"world_from_vehicle": f["pose"]}, "assets": [{"sensor_key": "FRONT", "asset_key": "image", "dataset_id": img, "data_id": ii[f["idx"]]}]
           + [{"sensor_key": s, "asset_key": a, "dataset_id": fus, "data_id": fi[f["idx"]], "file_id": files[fi[f["idx"]]][k]} for s, a, k in [("TOP", "cloud", "cloud")] + [(c, "calibration", "calibration") for c in cams] + [(c, "image", f"camera_image_{names.index(c)}") for c in cams if c != "FRONT"]]} for f in doc["frames"]]
body = {"source_key": doc["segment"], "dataset_version": "waymo-2.0", "format": "xtreme1", "frames": frames}
blind = N // 2; lacking = body | {"frames": [f | {"assets": [a for a in f["assets"] if f["idx"] != blind or (a["sensor_key"], a["asset_key"]) != ("FRONT", "calibration")]} for f in frames]}
r = call("POST", f"/vam/v1/projects/{pid}/sequences", lacking, M); check("TC-10: bản sao thiếu hiệu chuẩn camera trước ở một khung bị từ chối, nêu khung và camera", r[0] == 400 and str(blind) in r[1]["message"] and "FRONT" in r[1]["message"] and sql(f"SELECT COUNT(*) FROM vam_sequence WHERE project_id={pid};") == "0", f"HTTP {r[0]} {r[1].get('message')}")
r, t = timed(call, "POST", f"/vam/v1/projects/{pid}/sequences", body, M); seq = expect("Đăng ký đoạn", r, 202)["sequence_id"]; check("Đăng ký xong trong 10 giây", t < 10, f"{t} giây")
one = lambda q: [tuple(map(int, x.split("\t"))) for x in sql(q).split("\n")]
check("Số khung và mọi thời điểm khớp nguồn", one(f"SELECT idx,timestamp_us FROM vam_frame WHERE sequence_id={seq} ORDER BY idx;") == [(f["idx"], f["timestamp_us"]) for f in doc["frames"]], N)
r = call("POST", f"/vam/v1/projects/{pid}/sequences", body, M); check("Nạp lại cùng phiên bản không tạo đoạn thứ hai", len(one(f"SELECT id FROM vam_sequence WHERE project_id={pid};")) == 1, f"HTTP {r[0]} {r[1].get('code')}")

check("Mỗi khung đủ ảnh, hiệu chỉnh của từng camera và một đám mây điểm", one(f"SELECT COUNT(*) FROM vam_frame_asset WHERE sequence_id={seq};")[0][0] == N * (2 * len(cams) + 1), f"{len(cams)} camera")

print("-- Hộp 3D gốc của cả đoạn")
people = [P[k]["id"] for k in ("gan", "duyet1", "duyet2")]
for u, role in zip(people, ("annotator", "review1", "review2")): good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": u, "role": role}, M)
tasks = {}
for kind in ("box2d", "box3d"):
    tasks[kind] = good("POST", "/vam/v1/tasks", {"sequence_id": seq, "kind": kind, "first_idx": 0, "last_idx": N - 1}, M)["task_id"]; assert step(tasks[kind], "assign", M, annotator=people[0], reviewer1=people[1], reviewer2=people[2])[0] == 200
t3 = tasks["box3d"]; tracks = {}
for x in doc["boxes"]:
    if x["type"] == 1: tracks.setdefault(x["id"], []).append(x)
ops = [{"op": "create", "base_rev": 0, "id": i, "kind": "box3d", "class": "vehicle", "track": i, "source": "manual", "data": {"space": "ego", "excluded_frames": [], "size": v[0]["size"], "keyframes": [{"frame": x["idx"], "center": x["center"], "rotation": [np.cos(x["heading"] / 2), 0, 0, np.sin(x["heading"] / 2)], "occluded": False, "outside": False} for x in v]}} for i, v in tracks.items()]
L = expect("Khóa sửa", lock(t3, A, "waymo-tab-001"), 200)["lease_id"]; r, t = timed(patch, t3, A, L, ops); expect("Lưu mọi xe của đoạn trong một gói", r, 200); print("      ", r[1].get("message"), f"{len(ops)} xe, {sum(map(len, tracks.values()))} mốc, {t} giây")
r, t = timed(labels, t3, A); flat = lambda o: {(i, f): c for i, v in o for f, c in v}
saved, source = flat((i, [(k["frame"], k["center"]) for k in l["data"]["keyframes"]]) for i, l in r.items()), flat((i, [(x["idx"], x["center"]) for x in v]) for i, v in tracks.items())
check("Đọc lại đúng từng mốc, sai khác dưới 1e-9 m", saved.keys() == source.keys() and all(np.allclose(saved[k], source[k], rtol=0, atol=1e-9) for k in source), f"{t} giây"); free(t3, A, "waymo-tab-001", L)
print(f"dự án {pid}, việc {tasks}"); finish()
