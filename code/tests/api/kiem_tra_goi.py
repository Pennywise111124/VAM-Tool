"""K16: xuất bản nghiệm thu, nhập sang dự án trống, đọc lại, xuất lại rồi so.

Chạy: python kiem_tra_goi.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu> [tệp zip để lưu gói mẫu]
"""
import hashlib, io, json, sys, zipfile
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

from chung import P, call, check, expect, finish, good, kf, labels, lock, login, new, new_project, new_task, patch, rev, sql, st, step

WHO = ("quanly", "gan", "duyet1", "duyet2", "ngoai")
with ThreadPoolExecutor(5) as ex: T = dict(zip(WHO, ex.map(login, WHO)))
U = {k: P[k]["id"] for k in WHO}; M, A, R1, R2 = (T[k] for k in WHO[:4]); team = [U[k] for k in ("gan", "duyet1", "duyet2")]
lease = lambda t: lock(t, A, "tab")[1]["data"]["lease_id"]


def accept(t): return [step(t, "submit", A, lease_id=lease(t)), step(t, "approve", R1), step(t, "approve", R2)][-1][1]["data"]["snapshot"]["snapshot_id"]


def unpack(b): z = zipfile.ZipFile(io.BytesIO(b)); return {n: z.read(n) for n in z.namelist()}


def pack(files, fix=True):
    """Đóng gói lại. fix=True thì ghi lại kích thước và băm trong manifest."""
    files = dict(files)
    if fix: m = json.loads(files["manifest.json"]); m["files"] = [{"path": n, "size": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in files.items() if n != "manifest.json"]; files["manifest.json"] = json.dumps(m).encode()
    o = io.BytesIO()
    with zipfile.ZipFile(o, "w", zipfile.ZIP_DEFLATED) as z: [z.writestr(n, b) for n, b in files.items()]
    return o.getvalue()


rows = lambda b: [json.loads(x) for x in b.decode().splitlines()]
export = lambda p, ids, tok=M: call("POST", f"/vam/v1/projects/{p}/exports", {"snapshot_ids": ids, "format": "vam"}, tok)
load = lambda p, b, ok=False, tok=M: call("POST", f"/vam/v1/projects/{p}/imports" + ("?confirm=true" if ok else ""), raw=b, head={"Content-Type": "application/zip"}, tok=tok)
download = lambda j, tok=M: call("GET", f"/vam/v1/jobs/{j}/file", tok=tok, plain=True)

print("-- Tạo ba việc và nghiệm thu")
seq = st["sequence"]; t2, tm, t3 = (new_task(seq, k, M, team) for k in ("box2d", "mask2d", "box3d")); out = {"frame": 43, "occluded": False, "outside": True}
L = lease(t2); patch(t2, A, L, [new("a17", "xe-17", [kf(40), kf(41, 98), kf(42, 100, occ=True), out]), new("a18", "xe-18", [kf(42, 300)])]); expect("Xóa riêng khung 41 của a17", patch(t2, A, L, [{"op": "delete", "scope": "frame", "frame": 41, "id": "a17", "base_rev": 1}]), 200, "OK")
im = Image.new("L", (640, 400)); [im.putpixel((x, y), 255) for x in range(100, 110) for y in range(80, 90) if not (104 <= x < 106 and 84 <= y < 86)]; b = io.BytesIO(); im.save(b, "PNG"); png = b.getvalue()
L = lease(tm); up = call("PUT", f"/vam/v1/tasks/{tm}/uploads/m17.png", raw=png, head={"Content-Type": "image/png", "X-VAM-Lease-Id": L}, tok=A)[1]["data"]["upload_id"]
expect("Lưu mặt nạ có lỗ", patch(tm, A, L, [{"op": "create", "base_rev": 0, "id": "m17", "kind": "mask2d", "frame": 42, "class": "vehicle", "track": "xe-17", "source": "manual", "data": {"camera": "FRONT", "upload_id": up, "width": 640, "height": 400}}]), 200, "OK")
q = [0.9659258262890683, 0.0, 0.25881904510252074, 0.0]; expect("Lưu hộp nghiêng", patch(t3, A, lease(t3), [new("b17", "xe-17", None, kind="box3d", data={"space": "ego", "size": [4.4, 1.8, 1.5], "keyframes": [{"frame": 40, "center": [12, 2.5, 0.75], "rotation": q, "occluded": False, "outside": False}, {"frame": 42, "center": [13.6, 2.5, 0.75], "rotation": q, "size": [4.5, 1.8, 1.5], "occluded": True, "outside": False}, out]})]), 200, "OK")
ids = [accept(t) for t in (t2, tm, t3)]

print("-- Xuất")
r = expect("Quản lý xuất ba bản nghiệm thu", export(st["project_a"], ids), 202, "OK"); j = r["job_id"]
for who in ("gan", "duyet2", "ngoai"): expect(f"{who} không xuất được", export(st["project_a"], ids, T[who]), 403, "FORBIDDEN")
expect("Bản nghiệm thu không tồn tại", export(st["project_a"], [99999999]), 403, "FORBIDDEN"); d = expect("Xem tiến trình", call("GET", f"/vam/v1/jobs/{j}", tok=M), 200, "OK"); check("Tiến trình xong và có báo cáo", d["state"] == "done" and d["report"]["labels"] == 4 and d["report"]["tasks"] == 3, d["report"]["not_included"])
s, z = download(j); check("Tải gói đúng băm", s == 200 and hashlib.sha256(z).hexdigest() == r["report"]["sha256"]); check("Người gán không tải được gói", download(j, A)[0] == 403); F = unpack(z); mf = json.loads(F["manifest.json"]); lab = {x["id"]: x for x in rows(F["labels.jsonl"])}
if len(sys.argv) > 5: open(sys.argv[5], "wb").write(z)
check("Gói có đủ tệp", set(F) == {"manifest.json", "frames.jsonl", "labels.jsonl", "history.jsonl", "assets/m17.png"}, sorted(F)); check("Kích thước và băm từng tệp khớp manifest", all(len(F[x["path"]]) == x["size"] and hashlib.sha256(F[x["path"]]).hexdigest() == x["sha256"] for x in mf["files"]) and len(mf["files"]) == 4)
check("Khung có thời điểm nguyên", [(x["frame"], x["timestamp_us"]) for x in rows(F["frames.jsonl"])] == [(40, 1000000), (41, 1100000), (42, 1200000), (43, 1300000)]); check("a17 giữ mốc, cờ và dấu xóa", [k["frame"] for k in lab["a17"]["data"]["keyframes"]] == [40, 42, 43] and lab["a17"]["data"]["excluded_frames"] == [41]); check("Mặt nạ giữ từng byte", F["assets/m17.png"] == png)
text = b"".join(v for n, v in F.items() if n.endswith(("json", "jsonl"))).decode(); check("Gói không chứa email, mật khẩu hay phiên", "@" not in text and "password" not in text and "session" not in text)

print("-- Nhập sang dự án trống")
C, sC = new_project(M, "Dự án B", sys.argv[4]); own = f"(SELECT t.id FROM vam_task t JOIN vam_sequence s ON s.id=t.sequence_id WHERE s.project_id={C})"; count = lambda: sql(f"SELECT (SELECT COUNT(*) FROM vam_task WHERE id IN {own}),(SELECT COUNT(*) FROM vam_label_ref WHERE task_id IN {own}),(SELECT COUNT(*) FROM vam_label_version v JOIN vam_label_ref l ON l.id=v.label_id WHERE l.task_id IN {own}),(SELECT COUNT(*) FROM vam_upload WHERE task_id IN {own}),(SELECT COUNT(*) FROM vam_event WHERE task_id IN {own}),(SELECT COUNT(*) FROM vam_background_job WHERE project_id={C});"); n = count()
r = expect("Kiểm tra trước, chưa ghi", load(C, z), 200, "OK"); check("Báo cáo xem trước đúng và chưa ghi dòng nào", r["report"]["valid"] and r["report"]["labels"] == 4 and r["report"]["masks"] == 1 and count() == n); expect("Người gán không nhập được", load(C, z, tok=A), 403, "FORBIDDEN"); expect("Dự án đã có việc không nhận gói", load(st["project_a"], z), 409, "INVALID_STATE")


def edit(fn):
    x = rows(F["labels.jsonl"]); fn({r["id"]: r for r in x}, x); return pack(F | {"labels.jsonl": "\n".join(json.dumps(r) for r in x).encode()})


def man(fn): m = json.loads(F["manifest.json"]); fn(m); return pack(F | {"manifest.json": json.dumps(m).encode()})


key = lambda d, i, f: next(k for k in d[i]["data"]["keyframes"] if k["frame"] == f)
wrong = {"tệp bị sửa sau khi xuất": (400, pack(F | {"labels.jsonl": F["labels.jsonl"] + b" "}, False)), "đường dẫn ra ngoài thư mục": (400, pack(F | {"../x.png": b"1"})), "tệp thừa không khai báo": (400, pack(F | {"assets/x.png": b"1"}, False)), "không phải zip": (400, b"abc"), "dòng không phải JSON": (400, pack(F | {"labels.jsonl": b"{"})),
         "schema lạ": (400, man(lambda m: m.update(schema_version=2))), "đoạn chưa đăng ký": (409, man(lambda m: m["sequence"].update(source_key="s99"))), "sai thời điểm khung": (409, pack(F | {"frames.jsonl": F["frames.jsonl"].replace(b"1100000", b"1100001")})),
         "thiếu một khung của việc": (400, pack(F | {"frames.jsonl": b"\n".join(F["frames.jsonl"].splitlines()[:-1])})), "trùng mã việc với loại chưa hỗ trợ": (400, man(lambda m: m["tasks"].append({"task": t2, "kind": "points3d", "first_idx": 40, "last_idx": 43}))), "khung ghi hai lần": (400, pack(F | {"frames.jsonl": F["frames.jsonl"] + F["frames.jsonl"].splitlines()[0]})),
         "trùng mã": (422, edit(lambda d, x: x.append(d["a18"]))), "hộp ra ngoài ảnh": (422, edit(lambda d, x: key(d, "a18", 42).update(x=9999))), "thiếu cờ": (422, edit(lambda d, x: key(d, "a18", 42).pop("occluded"))), "quaternion không đơn vị": (422, edit(lambda d, x: key(d, "b17", 40).update(rotation=[1, 1, 0, 0]))), "khung xóa trùng mốc": (422, edit(lambda d, x: d["a17"]["data"].update(excluded_frames=[42]))),
         "lớp lạ": (422, edit(lambda d, x: d["a18"].update({"class": "voi"}))), "thiếu tệp mặt nạ": (422, edit(lambda d, x: d["m17"]["data"].update(mask="assets/khong-co.png"))), "nhãn của việc không có": (422, edit(lambda d, x: d["a18"].update(task=1)))}
for name, (s, b) in wrong.items(): r = load(C, b, True); check(f"{s}, {name}", r[0] == s and r[1]["code"] != "OK", r[1].get("message"))
check("Mọi gói sai đều không để lại gì", count() == n)
r = load(C, edit(lambda d, x: (key(d, "a17", 43).update(occluded=True), d["a18"]["data"].pop("excluded_frames")))); w = r[1]["data"]["report"]; check("Hai cờ cùng đúng và thiếu danh sách xóa: nhận kèm cảnh báo", w["valid"] and len(w["warnings"]) == 2, [x["message"] for x in w["warnings"]])
r = load(C, pack(F | {"manifest.json": json.dumps(json.loads(F["manifest.json"]) | {"tasks": mf["tasks"] + [{"task": 10**9, "kind": "points3d", "first_idx": 40, "last_idx": 43}]}).encode(), "labels.jsonl": F["labels.jsonl"] + json.dumps({"task": 10**9, "id": "p17", "rev": 1, "kind": "points3d", "frame": 42, "class": "vehicle", "track": "xe-17", "source": "manual", "data": {"cloud": "c42", "indices": [2], "instance": 17}}).encode()})); u = r[1]["data"]["report"]; check("Loại chưa hỗ trợ có danh sách riêng, phần còn lại vẫn hợp lệ", u["valid"] and len(u["unsupported"]) == 2 and u["labels"] == 4, u["unsupported"])
r = expect("Xác nhận nhập", load(C, z, True), 202, "OK"); m = {x["source_task"]: x["task_id"] for x in r["report"]["tasks"]}; expect("Nhập lần hai bị từ chối", load(C, z, True), 409, "INVALID_STATE"); check("Gói gốc được giữ lại", download(r["job_id"])[1] == z)
strip = lambda d: {k: {a: b for a, b in v.items() if a != "data"} | {"data": {a: b for a, b in v["data"].items() if a != "sha256"}} for k, v in d.items()}
for t, name in ((t2, "hộp 2D"), (tm, "mặt nạ"), (t3, "hộp nghiêng")): check(f"Đọc lại {name} giống dự án nguồn", strip(labels(t, M)) == strip(labels(m[t], M)))
s, b = call("GET", f"/vam/v1/tasks/{m[tm]}/annotations/m17/mask", tok=M, plain=True); px = Image.open(io.BytesIO(b)); check("Mặt nạ đọc lại đúng 96 pixel và lỗ 2×2", b == png and sum(1 for v in px.getdata() if v) == 96 and all(px.getpixel((x, y)) == 0 for x in (104, 105) for y in (84, 85)))

print("-- Duyệt ở dự án mới, xuất lại và nhập lần nữa")
for who, role in (("gan", "annotator"), ("duyet1", "review1"), ("duyet2", "review2")): good("POST", f"/vam/v1/projects/{C}/members", {"user_id": U[who], "role": role, "active": True}, M)
for t in m.values(): r = step(t, "assign", M, **dict(zip(("annotator", "reviewer1", "reviewer2"), team))); assert r[0] == 200, r
r = export(C, [accept(m[t]) for t in (t2, tm, t3)])[1]["data"]; z2 = download(r["job_id"])[1]; F2 = unpack(z2); back = {v: k for k, v in m.items()}; norm = lambda b, f=lambda x: x: sorted(json.dumps(x | {"task": f(x["task"])}, sort_keys=True) for x in rows(b))
check("Nhãn xuất lại giống hệt lần đầu", norm(F2["labels.jsonl"], back.get) == norm(F["labels.jsonl"]) and F2["assets/m17.png"] == png); D, _ = new_project(M, "Dự án B", sys.argv[4]); r = load(D, z2, True); check("Nhập lần hai vào dự án trống khác, không phát sinh cảnh báo", r[0] == 202 and r[1]["data"]["report"]["warnings"] == [], r[0])
finish()
