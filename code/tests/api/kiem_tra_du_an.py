"""K07: hai dự án thử, vai, giao việc, quyền đọc tệp và chặn đường ghi gốc.

Chạy: python kiem_tra_du_an.py <địa chỉ> <container MySQL> <thư mục chứa seg-s01-*.zip> <tệp trạng thái để ngoài repo>
Cần một tài khoản Lead: đặt VAM_LEAD_USER là email có trong VAM_LEADS của máy chủ và VAM_LEAD_PASSWORD. Chưa có tài khoản đó thì bài tự đăng ký, lúc ấy máy chủ phải mở đăng ký.
Mỗi lần chạy tạo tài khoản, dataset và dự án mới. Tệp trạng thái giữ mật khẩu thử, không đưa vào repo.
"""
import hashlib, json, os, secrets, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, uuid, zipfile
from concurrent.futures import ThreadPoolExecutor

BASE, DB, D, STATE = sys.argv[1:5]
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
run, fails, total = uuid.uuid4().hex[:6], 0, 0
BOUND = "This data belongs to a VAM project. Open it from the VAM task"


def raw(m, u, data=None, h=None):
    try:
        with op.open(urllib.request.Request(u, data=data, method=m, headers=h or {}), timeout=45) as r: return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e: return e.code, e.read(), e.headers


def call(m, p, js=None, tok=None, q=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    st, b, _ = raw(m, BASE + "/api" + p + ("?" + urllib.parse.urlencode(q) if q else ""), json.dumps(js).encode() if js is not None else None, h)
    try: return st, json.loads(b) if b else {}
    except ValueError: return st, {}


def good(m, p, js=None, tok=None, q=None):
    st, d = call(m, p, js, tok, q)
    if st >= 300 or d.get("code") != "OK": raise RuntimeError(f"{m} {p}: {st} {d.get('code')} {d.get('message')}")
    return d.get("data")


def check(n, ok, d=""):
    global fails, total
    total += 1; fails += not ok; print("ĐẠT  " if ok else "HỎNG ", n, "" if d == "" else f"| {d}", flush=True)


def expect(n, r, st, code=None):
    d = r[1]
    ok = r[0] == st and (code is None or d.get("code") == code)
    if st >= 400: ok = ok and bool((d.get("data") or {}).get("request_id"))
    check(n, ok, f"HTTP {r[0]} {d.get('code', '')} {d.get('message') or ''}".strip())
    return d.get("data")


def sql(q):
    r = subprocess.run(["docker", "exec", "-i", DB, "sh", "-c", 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -N xtreme1 2>/dev/null'], input=q.encode(), capture_output=True)
    if r.returncode: raise RuntimeError("SQL lỗi: " + q)
    return r.stdout.decode().strip()


def person(name):
    u = {"username": f"k07_{name}_{run}@example.com", "password": "K" + secrets.token_hex(8) + "1a"}
    good("POST", "/vam/v1/accounts", u, LEAD["token"]); own = u["password"] + "x"
    t = good("POST", "/user/first-password", u | {"newPassword": own})["token"]; u["password"] = own
    return {**u, "token": t, "id": good("GET", "/user/logged", tok=t)["id"]}


def lead():
    u = {"username": os.environ["VAM_LEAD_USER"], "password": os.environ["VAM_LEAD_PASSWORD"]}
    if call("POST", "/user/login", u)[1].get("code") != "OK": good("POST", "/user/register", u)
    t = good("POST", "/user/login", u)["token"]; return {**u, "token": t, "id": good("GET", "/user/logged", tok=t)["id"]}


def upload(name, kind, z, tok):
    ds = good("POST", "/dataset/create", {"name": f"{name}-{run}", "type": kind}, tok)["id"]
    pre = good("GET", "/data/generatePresignedUrl", tok=tok, q={"fileName": z + ".zip", "datasetId": ds})
    assert raw("PUT", pre["presignedUrl"], open(f"{D}/{z}.zip", "rb").read())[0] == 200
    ser = good("POST", "/data/upload", {"fileUrl": pre["accessUrl"], "datasetId": ds, "source": "LOCAL", "dataFormat": "XTREME1"}, tok)
    for _ in range(45):
        r = good("GET", "/data/findUploadRecordBySerialNumbers", tok=tok, q={"serialNumbers": str(ser)})
        if r and r[0]["status"] in ("PARSE_COMPLETED", "FAILED"): break
        time.sleep(1)
    assert r[0]["status"] == "PARSE_COMPLETED", r[0].get("errorMessage")
    return ds, {int(i["name"]): i for i in good("GET", "/data/findByPage", tok=tok, q={"pageNo": 1, "pageSize": 20, "datasetId": ds})["list"]}


def files(o, path=""):
    if isinstance(o, dict):
        if isinstance(o.get("file"), dict) and o["file"].get("url"): yield path, o["file"]
        for v in o.values(): yield from files(v, o.get("name") or path)
    elif isinstance(o, list):
        for v in o: yield from files(v, path)


print(f"== K07, lần chạy {run}\n-- Chuẩn bị")
LEAD = lead()
with ThreadPoolExecutor(3) as ex: P = dict(zip(("quanly", "gan", "duyet1", "duyet2", "quanlyB", "ngoai"), ex.map(person, ("quanly", "gan", "duyet1", "duyet2", "quanlyB", "ngoai"))))
T = {k: v["token"] for k, v in P.items()}; U = {k: v["id"] for k, v in P.items()}; M = T["quanly"]
if int(sql("SELECT COALESCE(MAX(id),0) FROM data;")) < 804: sql("ALTER TABLE data AUTO_INCREMENT = 804;")
if int(sql("SELECT COALESCE(MAX(id),0) FROM vam_task;")) < 12: sql("ALTER TABLE vam_task AUTO_INCREMENT = 12;")
imgDs, img = upload("k07-front", "IMAGE", "seg-s01-front", M)
fusDs, fus = upload("k07-fusion", "LIDAR_FUSION", "seg-s01-fusion", M)
ctlDs, ctl = upload("k07-doi-chung", "IMAGE", "seg-s01-front", M)
onto = good("POST", "/ontology/create", {"name": f"k07-{run}", "type": "IMAGE"}, M)
good("POST", "/class/create", {"ontologyId": onto, "name": "vehicle", "color": "#f39c12", "toolType": "BOUNDING_BOX", "toolTypeOptions": {}, "attributes": []}, M)
ontoCls = good("GET", f"/class/findAll/{onto}", tok=M)[0]["id"]
good("POST", "/datasetClass/copyFromOntologyCenter", {"datasetId": imgDs, "ontologyId": onto, "classIds": [ontoCls]}, M)
for ds, tool in ((fusDs, "CUBOID"), (ctlDs, "BOUNDING_BOX")): good("POST", "/datasetClass/create", {"datasetId": ds, "name": "vehicle", "color": "#f39c12", "toolType": tool, "toolTypeOptions": {}, "attributes": []}, M)
for ds in (imgDs, ctlDs): good("POST", "/datasetClassification/create", {"datasetId": ds, "name": "thoi-tiet", "inputType": "TEXT", "isRequired": False, "attribute": {}}, M)
cls = {ds: good("GET", f"/datasetClass/findAll/{ds}", tok=M)[0]["id"] for ds in (imgDs, fusDs, ctlDs)}
cfn = {ds: good("GET", f"/datasetClassification/findAll/{ds}", tok=M)[0]["id"] for ds in (imgDs, ctlDs)}
print(f"dataset ảnh {imgDs}, dataset LiDAR {fusDs}, dataset đối chứng {ctlDs}; khung 40-43 có dataId ảnh {[img[i]['id'] for i in range(40, 44)]}")

print("-- Dự án, lớp và thành viên")
check("Chưa đăng nhập bị từ chối", call("GET", "/vam/v1/projects")[0] == 401)
L = LEAD["token"]; make = lambda name, tok, v="classes-v1": call("POST", "/vam/v1/projects", {"name": name, "class_version": v}, tok); count = lambda table: int(sql(f"SELECT COUNT(*) FROM {table};"))
before = count("vam_project"); expect("Người không phải Lead không tạo được dự án", make("x", M), 403, "FORBIDDEN"); check("Không có dự án nào được ghi", count("vam_project") == before)
A = expect("Lead tạo dự án A", make(f"Dự án A {run}", L), 201, "OK")["project_id"]; B = expect("Lead tạo dự án B", make(f"Dự án B {run}", L), 201, "OK")["project_id"]
for p, who in ((A, "quanly"), (B, "quanlyB")):
    for uid, on in ((U[who], True), (LEAD["id"], False)): good("POST", f"/vam/v1/projects/{p}/members", {"user_id": uid, "role": "manager", "active": on}, L)
expect("Lead đã rút khỏi dự án thì không đọc được dự án", call("GET", f"/vam/v1/projects/{A}/members", tok=L), 403, "FORBIDDEN")
expect("Quản lý dự án vẫn không tạo được dự án mới", make("x", M), 403, "FORBIDDEN")
acc = lambda tok, **k: call("POST", "/vam/v1/accounts", {"username": f"k07_moi_{run}@example.com", "password": "K" + run + "matkhau1"} | k, tok)
before = count("user"); expect("Quản lý dự án không cấp được tài khoản", acc(M), 403, "FORBIDDEN"); check("Chưa đăng nhập không cấp được tài khoản", acc(None)[0] == 401); expect("Mật khẩu yếu bị từ chối", acc(L, password="ngan"), 400, "PARAM_ERROR"); expect("Sai dạng email bị từ chối", acc(L, username="khong-phai-email"), 400, "PARAM_ERROR"); check("Không tài khoản nào được ghi", count("user") == before)
r = acc(L); expect("Lead cấp tài khoản", r, 201, "OK"); check("Câu trả lời không có mật khẩu", set(r[1]["data"]) == {"user_id", "username"}); check("Tài khoản mới phải đổi mật khẩu trước", call("POST", "/user/login", {"username": f"k07_moi_{run}@example.com", "password": "K" + run + "matkhau1"})[1].get("code") == "PASSWORD_CHANGE_REQUIRED")
expect("Cấp trùng tài khoản, kể cả khác chữ hoa", acc(L, username=f"K07_MOI_{run}@example.com"), 409, "INVALID_STATE")
check("Hồ sơ ghi đúng ai là Lead", (good("GET", "/vam/v1/me", tok=L)["is_lead"], good("GET", "/vam/v1/me", tok=M)["is_lead"]) == (True, False))
expect("Phiên bản lớp lạ bị từ chối", make("x", L, "classes-v9"), 400, "PARAM_ERROR")
expect("Thiếu tên dự án bị từ chối", call("POST", "/vam/v1/projects", {"class_version": "classes-v1"}, L), 400, "PARAM_ERROR")
mem = lambda who, role, tok, p=None, active=True: call("POST", f"/vam/v1/projects/{p or A}/members", {"user_id": U[who], "role": role, "active": active}, tok)
for w, r in (("gan", "annotator"), ("duyet1", "review1"), ("duyet2", "review2")): expect(f"Thêm vai {r}", mem(w, r, M), 201, "OK")
expect("Người ngoài không thêm được thành viên", mem("ngoai", "manager", T["ngoai"]), 403, "FORBIDDEN")
expect("Người gán không tự nâng quyền", mem("gan", "manager", T["gan"]), 403, "FORBIDDEN")
expect("Quản lý dự án B không thêm được vào A", mem("quanlyB", "manager", T["quanlyB"]), 403, "FORBIDDEN")
expect("Vai lạ bị từ chối", mem("ngoai", "admin", M), 400, "PARAM_ERROR")
expect("Không gỡ được quản lý cuối cùng", mem("quanly", "manager", M, active=False), 409, "INVALID_STATE")
c = expect("Đọc danh mục lớp", call("GET", f"/vam/v1/projects/{A}/classes", tok=T["gan"]), 200, "OK")
check("classes-v1 đủ 13 lớp", [k["key"] for k in c["classes"]] == ["vehicle", "pedestrian", "cyclist", "sign", "lane", "lane_line", "road_surface", "building", "vegetation", "road_edge", "crosswalk", "speed_bump", "stop_sign"])
expect("Người dự án B không đọc lớp của A", call("GET", f"/vam/v1/projects/{A}/classes", tok=T["quanlyB"]), 403, "FORBIDDEN")
miss = call("GET", "/vam/v1/projects/99999999/classes", tok=T["quanlyB"]); den = call("GET", f"/vam/v1/projects/{A}/classes", tok=T["quanlyB"])
check("Dự án không tồn tại và dự án cấm trả lời giống nhau", (miss[0], miss[1]["code"], miss[1]["message"]) == (den[0], den[1]["code"], den[1]["message"]))

print("-- Gắn dataset và nạp đoạn")
bind = lambda p, ds, key, tok, k=None: call("POST", f"/vam/v1/projects/{p}/datasets", {"dataset_id": ds, "source_version": "synthetic-1", "classes": [{"class_id": k or cls[ds], "key": key}]}, tok)
expect("Quản lý B không gắn được dataset của người khác", bind(B, imgDs, "vehicle", T["quanlyB"]), 403, "FORBIDDEN")
expect("Lớp không hợp công cụ bị từ chối", bind(A, imgDs, "lane", M), 400, "PARAM_ERROR")
lock = good("POST", "/data/annotate", {"datasetId": imgDs, "dataIds": [img[42]["id"]], "operateItemType": "SINGLE_DATA"}, M)
expect("Không gắn khi còn người sửa ở Xtreme1", bind(A, imgDs, "vehicle", M), 409, "INVALID_STATE")
good("POST", f"/data/unLock/{lock}", tok=M)
link = lambda i: next(files(i["content"]))[1]["url"]
direct = lambda u: raw("GET", u)[0]
old, free = link(img[42]), link(ctl[42]); check("Trước khi gắn, đường dẫn tệp mở được", direct(old) == 200 and direct(free) == 200)
expect("Gắn dataset ảnh", bind(A, imgDs, "vehicle", M), 201, "OK")
expect("Gắn dataset LiDAR", bind(A, fusDs, "vehicle", M), 201, "OK")
check("Đường dẫn tệp lấy trước khi gắn không còn mở được", direct(old) == 403, direct(old)); check("Đường dẫn của dataset thường vẫn mở được", direct(free) == 200)
check("Thêm dấu gạch chéo không vòng qua được", direct(old.replace("/minio/", "//minio//")) == 403)
check("Không hỏi thẳng được đường kiểm tra kho tệp", raw("GET", BASE + "/api/vam/v1/storage-access", h={"X-Dataset-Id": str(ctlDs)})[0] == 404)
expect("Gắn lần hai bị từ chối", bind(A, imgDs, "vehicle", M), 409, "INVALID_STATE")

frames, want = [], {}
zi, zf = (zipfile.ZipFile(f"{D}/{z}.zip") for z in ("seg-s01-front", "seg-s01-fusion"))
sha = lambda z, end: hashlib.sha256(z.read(next(n for n in z.namelist() if n.endswith(end)))).hexdigest()
for f in range(40, 44):
    ids = {}
    for n in zf.namelist():
        folder, name = n.split("/")[-2:]
        if name.startswith(f"{f}."): ids[folder] = int(sql(f"SELECT f.id FROM file f WHERE f.name='{name}' AND JSON_CONTAINS((SELECT JSON_EXTRACT(content,'$[*].files[*].fileId') FROM data WHERE id={fus[f]['id']}), CAST(f.id AS CHAR));") or 0)
    names = {"image": next(k for k in ids if "image" in k), "cloud": next(k for k in ids if "point_cloud" in k), "calibration": "camera_config"}
    assets = [{"sensor_key": "FRONT", "asset_key": "image", "dataset_id": imgDs, "data_id": img[f]["id"]},
              {"sensor_key": "TOP", "asset_key": "cloud", "dataset_id": fusDs, "data_id": fus[f]["id"], "file_id": ids[names["cloud"]]},
              {"sensor_key": "FRONT", "asset_key": "calibration", "dataset_id": fusDs, "data_id": fus[f]["id"], "file_id": ids[names["calibration"]]}]
    frames.append({"idx": f, "timestamp_us": 1000000 + 100000 * (f - 40), "assets": assets})
    ext = {k: next(n for n in zf.namelist() if n.split("/")[-2] == v and n.split("/")[-1].startswith(f"{f}.")) for k, v in names.items()}
    want[(f, "image")] = sha(zi, f"/{f}.jpg"); want[(f, "cloud")] = sha(zf, ext["cloud"]); want[(f, "calibration")] = sha(zf, ext["calibration"])
seq = {"source_key": "s01", "dataset_version": "synthetic-1", "format": "xtreme1", "frames": frames}

print("-- Đọc lại nguồn khi trình duyệt đã mất bản kê")
src = lambda tok, p=None: call("GET", f"/vam/v1/projects/{p or A}/datasets", tok=tok)
check("Đường gốc đã chặn quản lý đọc danh sách khung", call("GET", "/data/findByPage", tok=M, q={"pageNo": 1, "pageSize": 20, "datasetId": imgDs})[0] == 403)
s = expect("Quản lý đọc lại dataset đã gắn", src(M), 200, "OK"); kho = {x["type"]: x for x in s["datasets"]}
check("Đủ hai dataset, đúng loại và phiên bản nguồn", {k: (v["dataset_id"], v["source_version"]) for k, v in kho.items()} == {"IMAGE": (imgDs, "synthetic-1"), "LIDAR_FUSION": (fusDs, "synthetic-1")})
check("Đủ ánh xạ lớp", all([(c["class_id"], c["key"]) for c in v["classes"]] == [(cls[v["dataset_id"]], "vehicle")] for v in kho.values()))
tep = lambda d, word: next(x["file_id"] for x in d["files"] if word in x["folder"])
anh, diem = ({int(d["name"]): d for d in kho[k]["data"]} for k in ("IMAGE", "LIDAR_FUSION")); dung = json.loads(json.dumps(frames))
for x in dung:
    a, b = anh[x["idx"]], diem[x["idx"]]; tep(a, "image")
    for y, d, word in zip(x["assets"], (a, b, b), (None, "point_cloud", "camera_config")): y |= {"data_id": d["data_id"]} | ({"file_id": tep(d, word)} if word else {})
check("Dựng lại đúng bản kê khung chỉ từ API này", dung == frames and sorted(anh) == sorted(diem) == [40, 41, 42, 43])
check("Chưa nạp thì chưa có đoạn, và không có đường dẫn tệp", s["sequences"] == [] and "http" not in json.dumps(s) and "path" not in json.dumps(s))
r = expect("Dự án chưa gắn gì đọc được", src(T["quanlyB"], B), 200, "OK"); check("Dự án chưa gắn gì trả danh sách rỗng", r["datasets"] == [] and r["sequences"] == [])
for ten in ("gan", "duyet1", "ngoai", "quanlyB"): expect(f"{ten} không đọc được nguồn của dự án A", src(T[ten]), 403, "FORBIDDEN")
check("Chưa đăng nhập thì bị từ chối", src(None)[0] == 401)

post = lambda s, tok=M, p=None: call("POST", f"/vam/v1/projects/{p or A}/sequences", s, tok)
bad = json.loads(json.dumps(seq)); bad["frames"][1]["timestamp_us"] = 1
expect("Mốc giờ lùi bị từ chối", post(bad), 400, "PARAM_ERROR")
bad = json.loads(json.dumps(seq)); bad["frames"][0]["assets"][0]["data_id"] = ctl[40]["id"]
expect("dataId không thuộc dataset bị từ chối", post(bad), 400, "PARAM_ERROR")
bad = json.loads(json.dumps(seq)); bad["frames"][0]["assets"][0]["dataset_id"] = ctlDs
expect("Dataset chưa gắn bị từ chối", post(bad), 400, "PARAM_ERROR")
bad = json.loads(json.dumps(seq)); bad["frames"][0]["assets"][1]["file_id"] = 1
expect("Tệp không thuộc dataId bị từ chối", post(bad), 400, "PARAM_ERROR")
bad = json.loads(json.dumps(seq)); bad["frames"][2]["assets"].pop(2); r = post(bad)
expect("Khung thiếu hiệu chỉnh bị từ chối", r, 400, "PARAM_ERROR"); check("Lỗi nêu đúng khung 42 và camera FRONT", "42" in r[1]["message"] and "FRONT" in r[1]["message"])
check("Các lần nạp hỏng không để lại đoạn nào", sql(f"SELECT COUNT(*) FROM vam_sequence WHERE project_id={A};") == "0")
expect("Người gán không nạp được đoạn", post(seq, T["gan"]), 403, "FORBIDDEN")
r = expect("Nạp đoạn s01 bằng bản kê dựng lại", post(seq | {"frames": dung}), 202, "OK"); S = r["sequence_id"]
check("Đọc lại nguồn thấy đoạn vừa nạp", src(M)[1]["data"]["sequences"] == [{"sequence_id": S, "source_key": "s01", "dataset_version": "synthetic-1", "status": "ready"}])
again = expect("Nạp lại cùng nguồn", post(seq), 202, "OK"); check("Nạp lại không tạo đoạn trùng", again["sequence_id"] == S and again["reused"])
j = expect("Đọc công việc nạp", call("GET", f"/vam/v1/jobs/{r['job_id']}", tok=M), 200, "OK"); check("Công việc nạp đã xong", j["state"] == "done" and j["progress"] == 100)
expect("Người ngoài không đọc được công việc nạp", call("GET", f"/vam/v1/jobs/{r['job_id']}", tok=T["ngoai"]), 403, "FORBIDDEN")

print("-- Việc và giao việc")
new = lambda kind, a=40, b=43, tok=M, **k: call("POST", "/vam/v1/tasks", {"sequence_id": S, "kind": kind, "first_idx": a, "last_idx": b, **k}, tok)
expect("Khoảng khung thiếu bị từ chối", new("box2d", 40, 50), 400, "PARAM_ERROR")
expect("Chế độ theo vết chưa nhận", new("box2d", box_mode="track"), 400, "PARAM_ERROR")
expect("Người gán không tạo được việc", new("box2d", tok=T["gan"]), 403, "FORBIDDEN")
task = {k: expect(f"Tạo việc {k}", new(k, a, b, **m), 201, "OK")["task_id"] for k, a, b, m in (("box2d", 40, 43, {"box_mode": "manual"}), ("mask2d", 42, 42, {}), ("box3d", 40, 43, {}))}
t12, t13, t14 = task["box2d"], task["mask2d"], task["box3d"]; print("mã việc:", task)
check("Bỏ trống chế độ thì việc hộp mới bật nội suy, mặt nạ không có chế độ", [call("GET", f"/vam/v1/tasks/{t}", tok=M)[1]["data"].get("box_mode") for t in (t12, t13, t14)] == ["manual", None, "interpolate"])
who = {"annotator": U["gan"], "reviewer1": U["duyet1"], "reviewer2": U["duyet2"]}
asg = lambda t, rev, opn, tok=M, **k: call("POST", f"/vam/v1/tasks/{t}/assign", {**who, "task_rev": rev, "client_op": opn, **k}, tok)
expect("Một người giữ hai vai bị từ chối", asg(t12, 1, "x1", reviewer1=U["gan"]), 409, "INVALID_STATE")
expect("Người không có vai bị từ chối", asg(t12, 1, "x2", reviewer2=U["ngoai"]), 409, "INVALID_STATE")
expect("Người gán không tự giao việc được", asg(t12, 1, "x3", T["gan"]), 403, "FORBIDDEN")
expect("Phiên bản cũ bị từ chối", asg(t12, 9, "x4"), 409, "STALE_REV")
with ThreadPoolExecutor(6) as ex: same = list(ex.map(lambda _: asg(t12, 1, "giao-12"), range(6)))
check("Gửi lặp 6 lần đồng thời cho một kết quả", all(s[0] == 200 and s[1]["data"] == same[0][1]["data"] for s in same), sorted({s[0] for s in same}))
check("Gửi lặp chỉ ghi một lần giao", sql(f"SELECT COUNT(*) FROM vam_event WHERE task_id={t12} AND action='assign';") == "1")
expect("Dùng lại client_op cho nội dung khác", asg(t12, 1, "giao-12", reviewer1=U["duyet2"], reviewer2=U["duyet1"]), 409, "OP_REUSED")
for t in (t13, t14): expect(f"Giao việc {t}", asg(t, 1, f"giao-{t}"), 200, "OK")
su_kien = lambda t: sql(f"SELECT COUNT(*),MAX(id) FROM vam_event WHERE task_id={t};"); truoc = su_kien(t14)
r = expect("Gửi lại đúng ba người cũ thì không cần lý do", asg(t14, 2, "nhu-cu"), 200, "OK")
check("Không ai đổi thì phiên bản giữ nguyên, lịch sử không thêm dòng", (r["task_rev"], su_kien(t14)) == (2, truoc), (r["task_rev"], su_kien(t14)))
d = expect("Người gán mở việc 2D", call("GET", f"/vam/v1/tasks/{t12}", tok=T["gan"]), 200, "OK")
check("Người gán được sửa, thấy đủ 4 khung và đúng vai", d["permission"] == {"role": "annotator", "manager": False, "can_edit": True} and len(d["frames"]) == 4 and d["box_mode"] == "manual")
d1 = call("GET", f"/vam/v1/tasks/{t12}", tok=T["duyet1"])[1]["data"]; check("Người duyệt 1 chỉ đọc", d1["permission"] == {"role": "review1", "manager": False, "can_edit": False})
d3 = call("GET", f"/vam/v1/tasks/{t13}", tok=T["gan"])[1]["data"]
same806 = {a["data_id"] for x in (d, d3) for f in x["frames"] if f["frame"] == 42 for a in f["assets"]}
check("Việc 2D và phân đoạn dùng chung dataId khung 42", same806 == {img[42]["id"]}, same806)
check("Việc 2D chỉ có tệp ảnh", {a["asset_key"] for f in d["frames"] for a in f["assets"]} == {"image"})
for w in ("quanlyB", "ngoai"): expect(f"{w} không mở được việc", call("GET", f"/vam/v1/tasks/{t12}", tok=T[w]), 403, "FORBIDDEN")
mine = good("GET", "/vam/v1/tasks", tok=T["gan"], q={"mine": "true"}); check("Danh sách việc của người gán", [i["task_id"] for i in mine["items"]] == [t12, t13, t14])
p1 = good("GET", "/vam/v1/tasks", tok=T["gan"], q={"mine": "true", "limit": 2}); p2 = good("GET", "/vam/v1/tasks", tok=T["gan"], q={"mine": "true", "limit": 2, "cursor": p1["next_cursor"]})
check("Phân trang không sót việc", [i["task_id"] for i in p1["items"] + p2["items"]] == [t12, t13, t14] and p2["next_cursor"] is None)
check("Dự án B không có việc nào", good("GET", "/vam/v1/tasks", tok=T["quanlyB"])["items"] == [])
ev = good("GET", f"/vam/v1/tasks/{t12}/events", tok=T["gan"]); check("Lịch sử việc", [(e["action"], e["old_state"], e["new_state"]) for e in ev] == [("create", None, "unassigned"), ("assign", "unassigned", "annotating")])

print("-- Đọc tệp (TC-47, phần tệp)")
get = lambda k, tok=None: raw("GET", f"{BASE}/api/vam/v1/sequences/{S}/files/{k}", h={"Authorization": "Bearer " + tok} if tok else {})
meta = expect("Quản lý đọc đoạn", call("GET", f"/vam/v1/sequences/{S}/meta", tok=M), 200, "OK")
keys = {(f["frame"], a["asset_key"]): a["file_key"] for f in meta["frames"] for a in f["assets"]}
got = {k: get(v, M) for k, v in keys.items()}
check("12 tệp tải về trùng SHA-256 với gốc", len(got) == 12 and all(g[0] == 200 and hashlib.sha256(g[1]).hexdigest() == want[k] for k, g in got.items()))
check("Tệp không cho lưu ở bộ nhớ đệm chung", "no-store" in got[(42, "image")][2]["Cache-Control"] and "private" in got[(42, "image")][2]["Cache-Control"], got[(42, "image")][2]["Cache-Control"])
check("Câu trả lời không lộ địa chỉ kho tệp", not any(x in json.dumps([meta, d]) for x in ("X-Amz", "/minio/", "http://")))
k = keys[(42, "image")]
check("Mở ẩn danh bị từ chối", get(k)[0] == 401)
for w in ("quanlyB", "ngoai"): check(f"{w} không tải được tệp", get(k, T[w])[0] == 403)
check("Khóa tệp bịa bị từ chối", get("99999999", M)[0] == 403 and get("abc", M)[0] == 403)
good("POST", f"/vam/v1/projects/{A}/members", {"user_id": U["ngoai"], "role": "annotator"}, M)
check("Thành viên chưa được giao việc không tải được", get(k, T["ngoai"])[0] == 403)
expect("Đổi người mà thiếu lý do bị từ chối", asg(t13, 2, "doi-1", annotator=U["ngoai"]), 400, "PARAM_ERROR")
r = expect("Chuyển việc phân đoạn cho người khác", asg(t13, 2, "doi-13", annotator=U["ngoai"], reason="Thử đổi người"), 200, "OK")
check("Người mới tải được ảnh khung 42", get(k, T["ngoai"])[0] == 200)
check("Người mới không tải được khung ngoài việc", get(keys[(41, "image")], T["ngoai"])[0] == 403)
check("Người mới không tải được đám mây điểm", get(keys[(42, "cloud")], T["ngoai"])[0] == 403)
expect("Người cũ mất việc đã chuyển", call("GET", f"/vam/v1/tasks/{t13}", tok=T["gan"]), 403, "FORBIDDEN")
expect("Thu quyền người mới", mem("ngoai", "annotator", M, active=False), 201, "OK")
check("Sau khi thu quyền không tải được ngay", get(k, T["ngoai"])[0] == 403)
expect("Sau khi thu quyền không mở được việc", call("GET", f"/vam/v1/tasks/{t13}", tok=T["ngoai"]), 403, "FORBIDDEN")
expect("Trả việc phân đoạn về người gán", asg(t13, 3, "ve-13", reason="Trả lại"), 200, "OK")
out = good("POST", "/user/login", {k2: P["gan"][k2] for k2 in ("username", "password")})["token"]
check("Đăng xuất qua API VAM", get(k, out)[0] == 200 and call("POST", "/vam/v1/auth/logout", tok=out)[0] == 204 and get(k, out)[0] == 401)

print("-- Đường gốc với dữ liệu đã gắn")
snap = lambda: sql(f"""SELECT MD5(GROUP_CONCAT(CONCAT_WS('|',id,name,status,annotation_status,split_type,is_deleted,content) ORDER BY id)) FROM data WHERE dataset_id IN ({imgDs},{fusDs});
SELECT COUNT(*) FROM data_annotation_object WHERE dataset_id IN ({imgDs},{fusDs}); SELECT COUNT(*) FROM data_edit WHERE dataset_id IN ({imgDs},{fusDs});
SELECT GROUP_CONCAT(CONCAT_WS('|',id,name,color,attributes) ORDER BY id) FROM dataset_class WHERE dataset_id IN ({imgDs},{fusDs}); SELECT GROUP_CONCAT(CONCAT_WS('|',id,name) ORDER BY id) FROM dataset_classification WHERE dataset_id IN ({imgDs},{fusDs});
SELECT GROUP_CONCAT(CONCAT_WS('|',id,name,description,is_deleted) ORDER BY id) FROM dataset WHERE id IN ({imgDs},{fusDs}); SELECT COUNT(*) FROM model_run_record WHERE dataset_id IN ({imgDs},{fusDs}); SELECT COUNT(*) FROM dataset;""")
i42, c42 = img[42]["id"], ctl[42]["id"]; mid = int(sql("SELECT id FROM model WHERE model_code='IMAGE_DETECTION' LIMIT 1;"))
obj = lambda c0: {"frontId": "x", "classId": c0, "classAttributes": {"type": "BOUNDING_BOX", "contour": {"points": []}}}
W = {  # tên: (method, đường dẫn, thân, tham số)
 "lưu nhãn": ("POST", "/annotate/data/save", {"datasetId": imgDs, "dataInfos": [{"dataId": i42, "objects": [obj(cls[imgDs])]}]}, None),
 "lưu nhãn, khai dataset khác": ("POST", "/annotate/data/save", {"datasetId": ctlDs, "dataInfos": [{"dataId": i42, "objects": [obj(cls[ctlDs])]}]}, None),
 "xóa hết nhãn, trộn với dữ liệu thường": ("POST", "/annotate/data/save", {"datasetId": ctlDs, "dataInfos": [{"dataId": c42, "objects": []}, {"dataId": i42, "objects": []}]}, None),
 "lấy khóa sửa": ("POST", "/data/annotate", {"datasetId": imgDs, "dataIds": [i42], "operateItemType": "SINGLE_DATA"}, None),
 "lấy khóa sửa, khai dataset khác": ("POST", "/data/annotate", {"datasetId": ctlDs, "dataIds": [i42], "operateItemType": "SINGLE_DATA"}, None),
 "gán bằng mô hình": ("POST", "/data/annotateWithModel", {"datasetId": imgDs, "dataIds": [i42], "modelCode": "IMAGE_DETECTION", "modelId": mid, "resultFilterParam": {"minConfidence": 0.5, "maxConfidence": 1, "classes": ["CAR"]}}, None),
 "chạy mô hình trên ảnh": ("POST", "/data/modelAnnotate", {"datasetId": imgDs, "dataIds": [i42], "modelCode": "IMAGE_DETECTION", "modelId": mid, "resultFilterParam": {"minConfidence": 0.5, "maxConfidence": 1, "classes": ["CAR"]}}, None),
 "đánh dấu hỏng": ("POST", f"/data/flow/markAsInvalid/{i42}", None, None),
 "đánh dấu hợp lệ": ("POST", f"/data/flow/markAsValid/{i42}", None, None),
 "nộp": ("POST", f"/data/flow/submit/{i42}", None, None),
 "chia tập theo dữ liệu": ("POST", "/data/split/dataIds", {"dataIds": [c42, i42], "splitType": "TRAINING"}, None),
 "chia tập theo bộ lọc": ("POST", "/data/split/filter", {"datasetId": imgDs, "targetDataType": "NOT_SPLIT", "totalSizeRatio": 100, "trainingRatio": 80, "validationRatio": 10, "testRatio": 10, "splittingBy": "ORDER", "sortBy": "NAME", "ascOrDesc": "ASC"}, None),
 "xóa dữ liệu": ("POST", "/data/deleteBatch", {"datasetId": imgDs, "ids": [i42]}, None),
 "xóa dữ liệu, khai dataset khác": ("POST", "/data/deleteBatch", {"datasetId": ctlDs, "ids": [i42]}, None),
 "xin link tải lên": ("GET", "/data/generatePresignedUrl", None, {"fileName": "a.zip", "datasetId": imgDs}),
 "nạp thêm tệp": ("POST", "/data/upload", {"fileUrl": "http://minio:9000/xtreme1/a.zip", "datasetId": imgDs, "source": "LOCAL", "dataFormat": "XTREME1"}, None),
 "sửa dataset": ("POST", f"/dataset/update/{imgDs}", {"name": "doi-ten", "type": "IMAGE"}, None),
 "xóa dataset": ("POST", f"/dataset/delete/{imgDs}", None, None),
 "thêm lớp": ("POST", "/datasetClass/create", {"datasetId": imgDs, "name": "moi", "color": "#fff", "toolType": "BOUNDING_BOX"}, None),
 "sửa lớp, khai dataset khác": ("POST", f"/datasetClass/update/{cls[imgDs]}", {"datasetId": ctlDs, "name": "moi", "color": "#fff", "toolType": "BOUNDING_BOX"}, None),
 "xóa lớp": ("POST", f"/datasetClass/delete/{cls[imgDs]}", None, None),
 "chép lớp từ ontology": ("POST", "/datasetClass/copyFromOntologyCenter", {"datasetId": imgDs, "ontologyId": onto, "classIds": [ontoCls]}, None),
 "đẩy thuộc tính từ ontology": ("POST", f"/class/pushAttributesToDataset/{ontoCls}", None, None),
 "nhập lớp hàng loạt": ("POST", "/ontology/saveClassAndClassificationBatch", {"desType": "DATASET", "desId": imgDs, "classes": [{"name": "moi", "color": "#fff", "toolType": "BOUNDING_BOX"}], "classifications": []}, None),
 "thêm phân loại": ("POST", "/datasetClassification/create", {"datasetId": imgDs, "name": "moi", "inputType": "TEXT", "attribute": {}}, None),
 "sửa phân loại, khai dataset khác": ("POST", f"/datasetClassification/update/{cfn[imgDs]}", {"datasetId": ctlDs, "name": "moi", "inputType": "TEXT", "attribute": {}}, None),
 "xóa phân loại": ("POST", f"/datasetClassification/delete/{cfn[imgDs]}", None, None),
 "tính độ giống nhau": ("POST", "/datasetSimilarityJob/submitJob", None, {"datasetId": imgDs}),
 "đọc danh sách dữ liệu": ("GET", "/data/findByPage", None, {"pageNo": 1, "pageSize": 10, "datasetId": imgDs}),
 "đọc một dữ liệu": ("GET", f"/data/info/{i42}", None, None),
 "đọc nhiều dữ liệu": ("GET", "/data/listByIds", None, {"dataIds": f"{c42},{i42}"}),
 "đọc dữ liệu kèm quan hệ": ("GET", "/data/listRelationByIds", None, {"dataIds": i42}),
 "đọc nhãn": ("GET", "/annotate/data/listByDataIds", None, {"dataIds": i42}),
 "đọc dữ liệu và kết quả": ("GET", "/data/getDataAndResult", None, {"datasetId": ctlDs, "dataIds": i42}),
 "xuất dữ liệu": ("GET", "/data/export", None, {"datasetId": imgDs}),
 "đọc thông tin dataset": ("GET", f"/dataset/info/{imgDs}", None, None),
 "đọc thống kê trạng thái": ("GET", f"/dataset/{imgDs}/statistics/dataStatus", None, None),
 "đọc thống kê theo lớp": ("GET", f"/dataset/{imgDs}/statistics/classObject", None, None),
 "đọc thống kê phân loại": ("GET", f"/dataset/{imgDs}/statistics/classificationData", None, None),
 "hỏi dataset đã có lớp": ("GET", "/dataset/findOntologyIsExistByDatasetId", None, {"datasetId": imgDs}),
 "nhận diện ảnh": ("POST", "/model/image/recognition", {"dataId": i42, "classes": ["CAR"]}, None),
}
before = snap()
for n, (m, p, js, q) in W.items():
    r = call(m, p, js, M, q); check(f"Chặn {n}", r[0] == 403 and r[1].get("message") == BOUND, "" if r[0] == 403 else f"HTTP {r[0]} {r[1].get('code')} {r[1].get('message')}")
check("Dữ liệu đã gắn không đổi sau các lần thử", snap() == before)
check("Dữ liệu đối chứng trong yêu cầu trộn không bị ghi", sql(f"SELECT CONCAT(split_type,'|',(SELECT COUNT(*) FROM data_annotation_object WHERE data_id={c42})) FROM data WHERE id={c42};") == "NOT_SPLIT|0")
lst = json.dumps(good("GET", "/dataset/findByPage", tok=M, q={"pageNo": 1, "pageSize": 100})); check("Dataset đã gắn không còn trong danh sách gốc", f"k07-front-{run}" not in lst and f"k07-doi-chung-{run}" in lst)
lst = json.dumps(good("GET", "/dataset/findByType", tok=M, q={"datasetTypes": "IMAGE"})); check("Danh sách theo loại cũng không còn dataset đã gắn", f"k07-front-{run}" not in lst and f"k07-doi-chung-{run}" in lst)
own = good("GET", "/data/findByScenarioPage", tok=M, q={"pageNo": 1, "pageSize": 10, "datasetId": ctlDs, "source": "DATASET_CLASS", "classId": cls[ctlDs], "datasetType": "IMAGE"}); check("Tìm theo lớp trên dữ liệu thường vẫn chạy", own is not None)

print("-- Đối chứng: dataset chưa gắn vẫn ghi được bằng đường gốc")
rec = good("POST", "/data/annotate", {"datasetId": ctlDs, "dataIds": [c42], "operateItemType": "SINGLE_DATA"}, M)
good("POST", "/annotate/data/save", {"datasetId": ctlDs, "dataInfos": [{"dataId": c42, "objects": [obj(cls[ctlDs])], "dataAnnotations": []}]}, M)
check("Lưu nhãn vào dataset thường", sql(f"SELECT COUNT(*) FROM data_annotation_object WHERE data_id={c42};") == "1")
good("POST", f"/data/flow/submit/{c42}", tok=M); check("Nộp dữ liệu thường", sql(f"SELECT annotation_status FROM data WHERE id={c42};") == "ANNOTATED")

json.dump({"people": P | {"lead": LEAD}, "project_a": A, "project_b": B, "sequence": S, "tasks": task, "datasets": {"image": imgDs, "fusion": fusDs, "control": ctlDs}, "classes": {str(k): v for k, v in cls.items()},
           "image_data": {f: img[f]["id"] for f in img}, "fusion_data": {f: fus[f]["id"] for f in fus}}, open(STATE, "w"))
print(f"== {total - fails}/{total} mục đạt"); sys.exit(fails > 0)
