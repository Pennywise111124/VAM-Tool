"""Mở đường cho nhãn điểm, bản đồ và nguồn AI.

Chạy: python kiem_tra_mo_duong.py <địa chỉ> <container MySQL> <tệp trạng thái> <thư mục đoạn mẫu>
"""
import gzip, hashlib, io, json, sys, uuid, zipfile
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from PIL import Image

from chung import (P, call, check, expect, finish, free, good, kf, labels, lock, login,
                   new, new_project, new_task, patch, rev, sql, step)

WHO = ("quanly", "gan", "duyet1", "duyet2")
with ThreadPoolExecutor(4) as ex:
    M, A, R1, R2 = ex.map(login, WHO)
team = [P[k]["id"] for k in WHO[1:]]
p, seq = new_project(M, "Mở đường", sys.argv[4])
for uid, role in zip(team, ("annotator", "review1", "review2")):
    good("POST", f"/vam/v1/projects/{p}/members", {"user_id": uid, "role": role, "active": True}, M)

print("-- Danh mục lớp và mã điểm")
catalog = good("GET", f"/vam/v1/projects/{p}/classes", tok=M)
keys = "vehicle pedestrian cyclist sign lane lane_line road_surface building vegetation"
keys += " road_edge crosswalk speed_bump stop_sign"
classes = {c["key"]: c for c in catalog["classes"]}
check("Đúng phiên bản và thứ tự 13 lớp", catalog["class_version"] == "classes-v1"
      and [c["key"] for c in catalog["classes"]] == keys.split())
points = "vehicle pedestrian cyclist sign road_surface building vegetation".split()
for code, key in enumerate(points, 1):
    c = classes.get(key, {})
    check(f"Mã điểm và cách đếm của {key}", c.get("code") == code
          and c.get("counted") is (code <= 4) and "points3d" in c.get("kinds", []))
check("Lớp khác không có mã điểm", all("code" not in c for k, c in classes.items() if k not in points))
maps = {"lane": "lane", "lane_line": "boundary", "road_edge": "boundary",
        "crosswalk": "map_area", "speed_bump": "map_area", "stop_sign": "map_point"}
for key, kind in maps.items():
    check(f"Lớp {key} nhận {kind}", kind in classes.get(key, {}).get("kinds", []))


def create_lane(sequence):
    body = {"sequence_id": sequence, "kind": "lane", "first_idx": 40, "last_idx": 43}
    return call("POST", "/vam/v1/tasks", body, M)


def lease(t):
    return lock(t, A, "tab")[1]["data"]["lease_id"]


def invalid(name, response, field, message=None):
    data = expect(name, response, 422, "INVALID_LABEL") or {}
    check(f"{name} báo đúng trường {field}", data.get("field") == field, data.get("field"))
    if message:
        actual = response[1].get("message", "")
        check(f"{name} báo đúng lý do", actual == message if message == pending else message in actual, actual)


print("-- Một bản đồ cho mỗi đoạn")
lane = new_task(seq, "lane", M, team)
expect("Không tạo bản đồ thứ hai", create_lane(seq), 409, "INVALID_STATE")
expect("Hủy việc bản đồ", step(lane, "cancel", M, reason="Thử hủy"), 200, "OK")
expect("Việc đã hủy vẫn được tính", create_lane(seq), 409, "INVALID_STATE")
expect("Khôi phục bản đồ", step(lane, "restore", M, reason="Tiếp tục gán"), 200, "OK")
tasks = {}
for kind in ("box2d", "mask2d", "box3d", "points3d"):
    tasks[kind] = new_task(seq, kind, M, team)
    other = new_task(seq, kind, M, team)
    if kind == "box2d":
        export_task = other
    check(f"Tạo được hai việc {kind}", other != tasks[kind])
box, mask, pts = tasks["box2d"], tasks["mask2d"], tasks["points3d"]

print("-- Kiểm tra kiểu và lớp trước khi lưu")
pending = "This kind cannot be saved yet"
wrong = "does not take this kind"
line = [[0, 0, 0], [10, 0, 0]]
shapes = {
    "lane": {"centerline": line, "successors": [], "predecessors": [], "neighbors": [], "boundaries": []},
    "boundary": {"polyline": line, "boundary_type": "broken_white"},
    "map_area": {"polygon": line + [[5, 2, 0]]},
    "map_point": {"position": [5, 2, 0], "lanes": []},
}


def feature(kind, key):
    return {"op": "create", "base_rev": 0, "id": "m1", "kind": kind, "class": key,
            "source": "manual", "data": {"space": "world"} | shapes[kind]}


def unchanged(t, before):
    counts = sql(f"""SELECT (SELECT COUNT(*) FROM vam_label_ref WHERE task_id={t}),
                     (SELECT COUNT(*) FROM vam_event WHERE task_id={t} AND action='save_labels');""")
    check("Không ghi nhãn, sự kiện lưu hay tăng phiên bản", counts == "0\t0" and rev(t) == before)


L, v = lease(lane), rev(lane)
for key, kind in maps.items():
    op = feature(kind, key)
    if key == "road_edge":
        op["data"]["boundary_type"] = "road_edge"
    invalid(f"Bản đồ {key} không cần ánh xạ", patch(lane, A, L, [op]), "kind", pending)
invalid("Vùng dùng sai lớp", patch(lane, A, L, [feature("map_area", "lane")]), "class")
invalid("Hộp trong việc làn", patch(lane, A, L, [new("a1", "xe-1", [kf(40)])]), "kind", wrong)
unchanged(lane, v)

Q, v = lease(pts), rev(pts)
vehicle = {"op": "create", "base_rev": 0, "id": "p17", "kind": "points3d", "frame": 42,
           "class": "vehicle", "track": "xe-17", "source": "manual",
           "data": {"cloud": "c42", "instance": 17, "point_count": 3}}
building = vehicle | {"class": "building", "data": vehicle["data"] | {"instance": 0}}
del building["track"]
invalid("Xe đã ánh xạ", patch(pts, A, Q, [vehicle]), "kind", pending)
invalid("Nhà chưa ánh xạ", patch(pts, A, Q, [building]), "class")
invalid("Làn trong việc điểm", patch(pts, A, Q, [feature("lane", "lane")]), "kind", wrong)
unchanged(pts, v)

print("-- Tệp tạm theo loại việc")
gz = gzip.compress(bytes(40))
buf = io.BytesIO()
Image.new("L", (640, 400), 255).save(buf, "PNG")
png = buf.getvalue()
H = lease(mask)


def put(t, token, name="42.label.gz", body=gz, mime="application/gzip"):
    return call("PUT", f"/vam/v1/tasks/{t}/uploads/{name}", tok=A, raw=body,
                head={"Content-Type": mime, "X-VAM-Lease-Id": token})


up = expect("Tải tệp của 10 điểm", put(pts, Q), 201, "OK") or {}
check("Có mã tệp và đúng kiểu gzip", bool(up.get("upload_id")) and up.get("content_type") == "application/gzip")
expect("Sai khóa", put(pts, str(uuid.uuid4())), 423)
for name, body, title in (("99.label.gz", gz, "Khung ngoài việc"), ("abc.gz", gz, "Tên sai dạng"),
                          ("42.label.gz", b"abc", "Gzip hỏng"),
                          ("42.label.gz", gzip.compress(bytes(39)), "Thiếu một byte"),
                          ("42.label.gz", gzip.compress(b""), "Giải nén ra tệp rỗng")):
    expect(title, put(pts, Q, name, body), 422)
for t, token, kind in ((pts, Q, "điểm"), (lane, L, "bản đồ")):
    expect(f"Việc {kind} từ chối PNG", put(t, token, "m17.png", png, "image/png"), 422)
for t, token, kind in ((mask, H, "mặt nạ"), (lane, L, "bản đồ")):
    expect(f"Việc {kind} từ chối gzip", put(t, token), 422)
saved = sql(f"SELECT id, width, height FROM vam_upload WHERE task_id IN ({pts},{lane},{mask});")
check("Chỉ lưu tệp điểm, hai kích thước đều NULL", saved == f"{up.get('upload_id')}\tNULL\tNULL")
check("Tải tệp không tăng phiên bản", rev(pts) == v)

print("-- Đọc tệp điểm của khung")
OUT = login("ngoai")


def points(t=pts, frame=42, tok=A, query=""):
    return call("GET", f"/vam/v1/tasks/{t}/points/{frame}{query}", tok=tok, plain=True)


check("Tệp tải lên mà chưa gắn thì khung vẫn trống", points() == (204, {}))
first_file = up.get("upload_id")
gz2 = gzip.compress(bytes(36) + b"\x01\x00\x11\x00")
second_file = (expect("Tải tệp thứ hai của khung", put(pts, Q, body=gz2), 201, "OK") or {}).get("upload_id")
# Máy chủ chưa gắn tệp vào nhãn, nên ghi thẳng hai phiên bản của một nhãn như lúc lưu xong.
key = f"CONCAT('vam/tasks/{pts}/', '%s', '.label.gz')"
sql(f"""UPDATE vam_upload SET used_at=UTC_TIMESTAMP(6) - INTERVAL 1 MINUTE WHERE id='{first_file}';
        INSERT INTO vam_label_ref (task_id, kind, external_id, track_id, class_key, source, rev)
        VALUES ({pts}, 'points3d', 'p17', 'xe-17', 'vehicle', 'manual', 2);
        SET @l = LAST_INSERT_ID();
        INSERT INTO vam_label_version (label_id, rev, payload, asset_key, digest)
        VALUES (@l, 1, '{{"data":{{"frame":42}}}}', {key % first_file}, REPEAT('0', 64)),
               (@l, 2, '{{"data":{{"frame":42}}}}', {key % second_file}, REPEAT('0', 64));""")
check("Chỉ tệp đã gắn được đọc", points() == (200, gz))
sql(f"UPDATE vam_upload SET used_at=UTC_TIMESTAMP(6) WHERE id='{second_file}';")
for who, token in (("Người gán", A), ("Người duyệt 1", R1), ("Người duyệt 2", R2), ("Quản lý", M)):
    check(f"{who} đọc đúng từng byte của tệp dùng sau cùng", points(tok=token) == (200, gz2))
check("Khung khác chưa có điểm", points(frame=41) == (204, {}))
check("Đọc tệp của nhãn ở bản hiện tại", points(query="?label=p17") == (200, gz2))
check("Đọc tệp của nhãn ở bản cũ", points(query="?label=p17&rev=1") == (200, gz))
expect("Người ngoài dự án", points(tok=OUT), 403, "FORBIDDEN")
expect("Người ngoài dự án hỏi khung trống", points(frame=41, tok=OUT), 403, "FORBIDDEN")
good("POST", f"/vam/v1/projects/{p}/members", {"user_id": P["ngoai"]["id"], "role": "annotator", "active": True}, M)
expect("Thành viên dự án không được giao việc", points(tok=OUT), 403, "FORBIDDEN")
check("Chưa đăng nhập", points(tok=None)[0] == 401)
expect("Khung ngoài việc", points(frame=99), 403, "FORBIDDEN")
expect("Việc không có", points(t=999999999), 403, "FORBIDDEN")
expect("Việc mặt nạ", points(t=mask), 403, "FORBIDDEN")
expect("Nhãn không có", points(query="?label=p18"), 403, "FORBIDDEN")
expect("Phiên bản không có", points(query="?label=p17&rev=9"), 403, "FORBIDDEN")
expect("Nhãn không nằm ở khung đó", points(frame=41, query="?label=p17"), 403, "FORBIDDEN")
expect("Có phiên bản mà thiếu nhãn", points(query="?rev=1"), 400, "PARAM_ERROR")
check("Đọc tệp không tăng phiên bản", rev(pts) == v)
for t, token in ((pts, Q), (lane, L), (mask, H)):
    free(t, A, "tab", token)

print("-- Nguồn nhãn và thời gian thao tác")
B = lease(box)
model = "vam-v1"
ai = new("a17", "xe-17", [kf(40), kf(42, 100)], source="ai", model_version=model, active_ms=1200)
other = new("a18", "xe-18", [kf(40, 300)])
for source in ("ai", "ai_edited"):
    invalid(f"{source} thiếu phiên bản", patch(box, A, B, [other | {"source": source}]), "model_version")
invalid("Gán tay kèm phiên bản", patch(box, A, B, [other | {"model_version": model}]), "model_version")
invalid("Nguồn model", patch(box, A, B, [other | {"source": "model"}]), "source")
expect("Thời gian âm", patch(box, A, B, [other | {"active_ms": -1}]), 400)


def history():
    return sql(f"""SELECT el.rev, COUNT(DISTINCT el.event_id), SUM(el.active_ms),
                          MIN(el.model_version='{model}'), COUNT(*)=COUNT(el.model_version)
                   FROM vam_event_label el JOIN vam_label_ref l ON l.id=el.label_id
                   WHERE l.task_id={box} GROUP BY el.rev ORDER BY el.rev;""").splitlines()


c, v = str(uuid.uuid4()), rev(box)
expect("Tạo nhãn AI", patch(box, A, B, [ai], c, v), 200, "OK")
check("Đọc lại nguồn AI", labels(box, A).get("a17", {}).get("source") == "ai")
first = history()
check("Lần tạo ghi phiên bản và tổng 1200 ms", first == ["1\t1\t1200\t1\t1"], first)
expect("Gửi lại lần tạo", patch(box, A, B, [ai], c, v), 200, "OK")
check("Không cộng thêm thời gian", history() == first and rev(box) == v + 1)

print("-- Tệp điểm trong yêu cầu lưu hộp")
files = [{"frame": 42, "upload_id": up.get("upload_id", "up-15-42")}]


def with_points(op, client, version):
    body = {"client_op": client, "lease_id": B, "task_rev": version, "ops": [op], "point_files": files}
    return call("PATCH", f"/vam/v1/tasks/{box}/annotations", body, A)


invalid("Hộp kèm tệp điểm", with_points(other, str(uuid.uuid4()), rev(box)), "point_files")
expect("Cùng mã nhưng thêm tệp điểm", with_points(ai, c, v), 409, "OP_REUSED")

update = {"op": "update", "id": "a17", "base_rev": 1, "data": {"keyframes": [kf(41, 98)]}}
expect("Thêm mốc cho nhãn AI", patch(box, A, B, [update]), 200, "OK")
edited = labels(box, A).get("a17", {})
check("Nhãn chuyển thành ai_edited và có mốc mới", edited.get("source") == "ai_edited"
      and any(k["frame"] == 41 for k in edited["data"]["keyframes"]))
rows = history()
check("Lần sửa giữ phiên bản mô hình", len(rows) == 2 and rows[:1] == first
      and rows[1].split("\t")[:2] == ["2", "1"] and rows[1].endswith("\t1\t1"), rows)


def measured(label):
    return sql(f"""SELECT IFNULL(el.active_ms, 'NULL') FROM vam_event_label el JOIN vam_label_ref l ON l.id=el.label_id
                   WHERE l.task_id={box} AND l.external_id='{label}' ORDER BY el.id;""").split()


check("Chỉ dòng đầu của lần tạo mang thời gian, lần sửa không gửi thời gian là chưa đo", measured("a17") == ["1200", "0", "NULL"], measured("a17"))
update = {"op": "update", "id": "a17", "base_rev": 2, "data": {"keyframes": [kf(41, 99)]}}
more = update | {"data": {"keyframes": [kf(42, 101)]}}
expect("Sửa hai khung, gửi 0 ms rồi 300 ms", patch(box, A, B, [update | {"active_ms": 0}, more | {"active_ms": 300}]), 200, "OK")
check("Hai lệnh của một nhãn cộng lại", measured("a17")[3:] == ["300", "0"], measured("a17"))
expect("Sửa và gửi đúng 0 ms", patch(box, A, B, [update | {"base_rev": 3, "active_ms": 0, "data": {"keyframes": [kf(41, 97)]}}]), 200, "OK")
check("0 ms đã đo khác với chưa đo", measured("a17")[5:] == ["0"], measured("a17"))
other.update(source="ai_edited", model_version=model)
expect("Tạo trực tiếp nhãn ai_edited", patch(box, A, B, [other]), 200, "OK")
check("Đọc lại nguồn ai_edited", labels(box, A).get("a18", {}).get("source") == "ai_edited")
free(box, A, "tab", B)

print("-- Kiểm tra gói có việc điểm và bản đồ")
t = export_task
E = lease(t)
expect("Lưu một hộp", patch(t, A, E, [new("a1", "xe-1", [kf(42)])]), 200, "OK")
expect("Nộp việc", step(t, "submit", A, lease_id=E), 200, "OK")
expect("Duyệt vòng một", step(t, "approve", R1), 200, "OK")
snap = expect("Nghiệm thu", step(t, "approve", R2), 200, "OK")["snapshot"]
body = {"snapshot_ids": [snap["snapshot_id"]], "format": "vam"}
job = expect("Xuất gói", call("POST", f"/vam/v1/projects/{p}/exports", body, M), 202, "OK")
status, raw = call("GET", f"/vam/v1/jobs/{job['job_id']}/file", tok=M, plain=True)
check("Tải gói", status == 200)
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    original = {n: z.read(n) for n in z.namelist()}
manifest = json.loads(original.pop("manifest.json"))
extra = [(15, "points3d"), (16, "lane")]
# Tránh trùng số việc nếu dự án mới nhận đúng mã 15 hoặc 16.
if manifest["tasks"][0]["task"] in (15, 16):
    manifest["tasks"][0]["task"] = 12
    for name in ("labels.jsonl", "history.jsonl"):
        lines = [json.loads(line) for line in original[name].splitlines()]
        original[name] = b"".join(json.dumps(row | {"task": 12}).encode() + b"\n" for row in lines)
for number, kind in extra:
    manifest["tasks"].append({"task": number, "kind": kind, "first_idx": 40, "last_idx": 43})

dest, fresh = new_project(M, "Nhập thử", sys.argv[4])


def preview(path):
    files = original | {path: gz}
    manifest["files"] = [{"path": n, "size": len(b), "sha256": hashlib.sha256(b).hexdigest()}
                         for n, b in files.items()]
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest))
        for n, b in files.items():
            z.writestr(n, b)
    return call("POST", f"/vam/v1/projects/{dest}/imports", tok=M, raw=out.getvalue(),
                head={"Content-Type": "application/zip"})


r = expect("Kiểm tra gói chưa xác nhận", preview("assets/points/15/42.label.gz"), 200, "OK") or {}
report = r.get("report", {})
unsupported = [(x["task"], x["kind"]) for x in report.get("unsupported", [])]
check("Gói hợp lệ, giữ một hộp và báo riêng hai việc", report.get("valid") is True
      and report.get("labels") == 1 and sorted(unsupported) == extra, unsupported)
for path in ("assets/points/15/x.label.gz", "assets/points/a/b/42.label.gz"):
    expect(f"Từ chối đường dẫn {path}", preview(path), 400)
check("Chưa tạo việc khi nhập thử", sql(f"SELECT COUNT(*) FROM vam_task WHERE sequence_id={fresh};") == "0")

print("-- Hai yêu cầu tạo bản đồ cùng lúc")
gate = Barrier(2)


def race():
    gate.wait(timeout=10)
    return create_lane(fresh)


with ThreadPoolExecutor(2) as ex:
    requests = [ex.submit(race) for _ in range(2)]
    results = sorted((f.result() for f in requests), key=lambda r: r[0])
expect("Một yêu cầu tạo được việc", results[0], 201, "OK")
expect("Yêu cầu còn lại bị từ chối", results[1], 409, "INVALID_STATE")
count = sql(f"SELECT COUNT(*) FROM vam_task WHERE sequence_id={fresh} AND kind='lane';")
check("Chỉ có một việc bản đồ trong cơ sở dữ liệu", count == "1")
finish()
