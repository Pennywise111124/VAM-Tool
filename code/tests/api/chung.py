"""Phần dùng chung của các bài kiểm tra API VAM. Tham số dòng lệnh: <địa chỉ> <container MySQL> <tệp trạng thái>."""
import json, subprocess, sys, time, urllib.error, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

BASE, DB, STATE = sys.argv[1:4]
st = json.load(open(STATE)); P = st["people"]; t12, t13, t14 = (st["tasks"][k] for k in ("box2d", "mask2d", "box3d"))
op = urllib.request.build_opener(urllib.request.ProxyHandler({})); fails = total = 0


def call(m, p, js=None, tok=None, raw=None, head=None, plain=False):
    h = {"Content-Type": "application/json"} | (head or {}) | ({"Authorization": "Bearer " + tok} if tok else {})
    try:
        with op.open(urllib.request.Request(BASE + "/api" + p, data=raw if raw is not None else json.dumps(js).encode() if js is not None else None, method=m, headers=h), timeout=45) as r: s, b = r.status, r.read()
    except urllib.error.HTTPError as e: s, b = e.code, e.read()
    return s, b if plain and s == 200 else json.loads(b) if b else {}


def check(n, ok, d=""):
    global fails, total
    total += 1; fails += not ok; print("ĐẠT  " if ok else "HỎNG ", n, "" if d == "" else f"| {d}", flush=True)


def expect(n, r, s, code=None): check(n, r[0] == s and (code is None or r[1].get("code") == code), f"HTTP {r[0]} {r[1].get('code', '')}".strip()); return r[1].get("data")


def sql(q): return subprocess.run(["docker", "exec", "-i", DB, "sh", "-c", 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -N xtreme1 2>/dev/null'], input=q.encode(), capture_output=True, check=True).stdout.decode().strip()


login = lambda who: call("POST", "/user/login", {k: P[who][k] for k in ("username", "password")})[1]["data"]["token"]
lock = lambda t, tok, tab, lease=None: call("POST", f"/vam/v1/tasks/{t}/lock", {"tab_id": tab} | ({"lease_id": lease} if lease else {}), tok)
free = lambda t, tok, tab, lease: call("DELETE", f"/vam/v1/tasks/{t}/lock", {"tab_id": tab, "lease_id": lease}, tok)
detail = lambda t, tok: call("GET", f"/vam/v1/tasks/{t}", tok=tok)[1]["data"]
expire = lambda t: sql(f"UPDATE vam_task SET lease_until = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE id={t};")
# Xóa khóa của ba việc mẫu, kể cả khóa của người đang mở. Chỉ bài khóa và bài lưu nhãn dùng, trên bộ việc riêng của chúng.
clear = lambda: sql(f"UPDATE vam_task SET lease_owner=NULL,lease_until=NULL,lease_id=NULL,session_ref=NULL,tab_id=NULL WHERE id IN ({t12},{t13},{t14});")
left = lambda iso: (datetime.fromisoformat(iso.replace("Z", "+00:00")) - datetime.now(timezone.utc)).total_seconds()


def good(m, p, js=None, tok=None, **k):
    s, d = call(m, p, js, tok, **k)
    if s >= 300 or d.get("code") != "OK": raise RuntimeError(f"{m} {p}: {s} {d.get('code')} {d.get('message')}")
    return d.get("data")


rev = lambda t: int(sql(f"SELECT rev FROM vam_task WHERE id={t};"))
kf = lambda f, x=96, y=80, w=80, h=60, occ=False: {"frame": f, "x": x, "y": y, "w": w, "h": h, "occluded": occ, "outside": False}
new = lambda i, track, kfs, **k: {"op": "create", "base_rev": 0, "id": i, "kind": "box2d", "class": "vehicle", "track": track, "source": "manual", "data": {"camera": "FRONT", "excluded_frames": [], "keyframes": kfs}} | k
patch = lambda t, tok, lease, ops, c=None, v=None: call("PATCH", f"/vam/v1/tasks/{t}/annotations", {"client_op": c or str(uuid.uuid4()), "lease_id": lease, "task_rev": v or rev(t), "ops": ops}, tok)


def person(name):
    """Tài khoản thử do Lead cấp, đã đổi mật khẩu tạm như lần đăng nhập đầu trên máy dùng chung."""
    u = {"username": f"{name}@example.com", "password": "K" + uuid.uuid4().hex[:16] + "1a"}; uid = good("POST", "/vam/v1/accounts", u, login("lead"))["user_id"]
    own = u["password"] + "x"; token = good("POST", "/user/first-password", u | {"newPassword": own})["token"]
    return u | {"password": own, "id": uid, "token": token}


def project(tok, name):
    """Lead tạo dự án, giao vai quản lý cho người giữ tok rồi rút ra."""
    lead = login("lead"); p = good("POST", "/vam/v1/projects", {"name": name, "class_version": "classes-v1"}, lead)["project_id"]
    for who, active in ((tok, True), (lead, False)): good("POST", f"/vam/v1/projects/{p}/members", {"user_id": good("GET", "/user/logged", tok=who)["id"], "role": "manager", "active": active}, lead)
    return p


labels = lambda t, tok: {x["id"]: x for x in call("GET", f"/vam/v1/tasks/{t}/annotations", tok=tok)[1]["data"]["labels"]}


def step(t, action, tok, c=None, v=None, **k):
    """Hộp trong các bài thử không theo chuyển động thật, nên nộp kèm lý do để QC không chặn."""
    if action == "submit": k.setdefault("reason", "bài thử")
    return call("POST", f"/vam/v1/tasks/{t}/{action}", {"task_rev": v or rev(t), "client_op": c or str(uuid.uuid4())} | k, tok)


def new_task(sequence, kind, manager, people):
    """Tạo việc 40-43, hộp ở chế độ gán tay, và giao cho ba người (gán, duyệt 1, duyệt 2)."""
    t = good("POST", "/vam/v1/tasks", {"sequence_id": sequence, "kind": kind, "first_idx": 40, "last_idx": 43} | ({"box_mode": "manual"} if kind in ("box2d", "box3d") else {}), manager)["task_id"]
    r = step(t, "assign", manager, **dict(zip(("annotator", "reviewer1", "reviewer2"), people))); assert r[0] == 200, r
    return t


def new_project(tok, name, D, classes=("vehicle",)):
    """Dự án mới có đủ đoạn mẫu s01: nạp hai dataset, gắn lớp, đăng ký khung 40-43. Trả về mã dự án và mã đoạn."""
    run = uuid.uuid4().hex[:6]; pid = project(tok, f"{name} {run}")

    def upload(kind, z):
        ds = good("POST", "/dataset/create", {"name": f"k07-{z[8:]}-{run}", "type": kind}, tok)["id"]
        pre = good("GET", f"/data/generatePresignedUrl?fileName={z}.zip&datasetId={ds}", tok=tok)
        with op.open(urllib.request.Request(pre["presignedUrl"], data=open(f"{D}/{z}.zip", "rb").read(), method="PUT"), timeout=45) as r: assert r.status == 200
        ser = good("POST", "/data/upload", {"fileUrl": pre["accessUrl"], "datasetId": ds, "source": "LOCAL", "dataFormat": "XTREME1"}, tok)
        for _ in range(45):
            r = good("GET", f"/data/findUploadRecordBySerialNumbers?serialNumbers={ser}", tok=tok)
            if r and r[0]["status"] in ("PARSE_COMPLETED", "FAILED"): break
            time.sleep(1)
        assert r[0]["status"] == "PARSE_COMPLETED", r
        for key in classes: good("POST", "/datasetClass/create", {"datasetId": ds, "name": key, "color": "#f39c12", "toolType": "CUBOID" if "FUSION" in kind else "BOUNDING_BOX", "toolTypeOptions": {}, "attributes": []}, tok)
        made = {c["name"]: c["id"] for c in good("GET", f"/datasetClass/findAll/{ds}", tok=tok)}
        ids = {int(i["name"]): i["id"] for i in good("GET", f"/data/findByPage?pageNo=1&pageSize=20&datasetId={ds}", tok=tok)["list"]}  # đọc trước khi gắn, sau đó đường gốc bị chặn
        good("POST", f"/vam/v1/projects/{pid}/datasets", {"dataset_id": ds, "source_version": "synthetic-1", "classes": [{"class_id": made[key], "key": key} for key in classes]}, tok)
        return ds, ids

    with ThreadPoolExecutor(2) as ex: (ids, img), (fds, fus) = ex.map(lambda a: upload(*a), (("IMAGE", "seg-s01-front"), ("LIDAR_FUSION", "seg-s01-fusion")))
    frames = []
    for f in range(40, 44):
        rows = [r.split("\t") for r in sql(f"SELECT f.id, f.path FROM file f WHERE JSON_CONTAINS((SELECT JSON_EXTRACT(content,'$[*].files[*].fileId') FROM data WHERE id={fus[f]}), CAST(f.id AS CHAR));").split("\n")]
        one = lambda word: int(next(i for i, p in rows if word in p))
        frames.append({"idx": f, "timestamp_us": 1000000 + 100000 * (f - 40), "assets": [{"sensor_key": "FRONT", "asset_key": "image", "dataset_id": ids, "data_id": img[f]},
            {"sensor_key": "TOP", "asset_key": "cloud", "dataset_id": fds, "data_id": fus[f], "file_id": one("point_cloud")}, {"sensor_key": "FRONT", "asset_key": "calibration", "dataset_id": fds, "data_id": fus[f], "file_id": one("camera_config")}]})
    return pid, good("POST", f"/vam/v1/projects/{pid}/sequences", {"source_key": "s01", "dataset_version": "synthetic-1", "format": "xtreme1", "frames": frames}, tok)["sequence_id"]


def finish():
    """Chỉ tổng kết. Mỗi bài tự nhả khóa do chính nó giữ."""
    print(f"== {total - fails}/{total} mục đạt"); sys.exit(fails > 0)
