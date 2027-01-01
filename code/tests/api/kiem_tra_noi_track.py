"""Nối track giữa hai việc kề nhau (H6): gợi ý, nối, gỡ, quyền, nhãn không đổi, xuất và nhập.

Chạy: python kiem_tra_noi_track.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu>
"""
import hashlib, io, json, sys, zipfile
from concurrent.futures import ThreadPoolExecutor

from chung import P, call, check, expect, finish, good, kf, lock, login, new, new_project, patch, rev, sql, st, step

WHO = ("quanly", "gan", "duyet1", "duyet2")
with ThreadPoolExecutor(4) as ex: T = dict(zip(WHO, ex.map(login, WHO)))
M, A, R1, R2 = (T[k] for k in WHO); team = [P[k]["id"] for k in WHO[1:]]


def project(name):
    pid, seq = new_project(M, name, sys.argv[4], ("vehicle", "pedestrian"))
    for who, role in (("gan", "annotator"), ("duyet1", "review1"), ("duyet2", "review2")): good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": P[who]["id"], "role": role, "active": True}, M)
    return pid, seq


def task(seq, kind, first, last, ops):
    t = good("POST", "/vam/v1/tasks", {"sequence_id": seq, "kind": kind, "first_idx": first, "last_idx": last, "box_mode": "manual"}, M)["task_id"]
    r = step(t, "assign", M, **dict(zip(("annotator", "reviewer1", "reviewer2"), team))); assert r[0] == 200, r
    if ops: r = patch(t, A, lock(t, A, "tab")[1]["data"]["lease_id"], ops); assert r[0] == 200, r
    return t


def accept(t): return [step(t, "submit", A, lease_id=lock(t, A, "tab")[1]["data"]["lease_id"]), step(t, "approve", R1), step(t, "approve", R2)][-1][1]["data"]["snapshot"]["snapshot_id"]


pid, seq = project("Noi track"); L = f"/vam/v1/projects/{pid}/track-links"
pair = lambda a, b, tok=M, p=None: call("GET", f"{L if p is None else f'/vam/v1/projects/{p}/track-links'}/pair?left={a}&right={b}", tok=tok)
link = lambda a, b, links, tok=M: call("POST", L, {"left_task": a, "right_task": b, "links": [dict(zip(("left_track", "right_track"), x)) for x in links]}, tok)
offered = lambda d: sorted((s["left_track"], s["right_track"]) for s in d["suggestions"])
one = lambda i, track, f, x, **k: new(i, track, [kf(f, x)], **k)

print("-- Hai việc hộp ảnh 40-41 và 42-43")
a = task(seq, "box2d", 40, 41, [one("l1", "xe-1", 41, 100), one("l2", "xe-2", 41, 300), one("l3", "xe-3", 41, 500), one("l4", "xe-4", 40, 100)])
b = task(seq, "box2d", 42, 43, [one("r1", "vat-7", 42, 110), one("r2", "vat-8", 42, 310, **{"class": "pedestrian"}), one("r3", "vat-9", 42, 420), one("r4", "vat-5", 43, 100)])
before = [rev(a), rev(b)]
found = [(p["left"]["task_id"], p["right"]["task_id"], p["linked"]) for p in good("GET", L, tok=M)]; check("Danh sách có đúng một cặp kề nhau", found == [(a, b, 0)], found)
d = expect("Xem cặp", pair(a, b), 200)
check("Chỉ gợi ý vật cùng lớp và chồng nhau ở mép", offered(d) == [("xe-1", "vat-7")], offered(d)); check("Gợi ý có độ chồng", 0.3 <= d["suggestions"][0]["overlap"] <= 1 and d["suggestions"][0]["distance_m"] is None, d["suggestions"])
edge = {t["track"]: t["at_edge"] for t in d["left"]["tracks"] + d["right"]["tracks"]}; check("Biết vật nào có ở khung sát mép", edge == {"xe-1": True, "xe-2": True, "xe-3": True, "xe-4": False, "vat-7": True, "vat-8": True, "vat-9": True, "vat-5": False}, edge)
expect("Đảo thứ tự hai việc bị từ chối", pair(b, a), 409, "INVALID_STATE")

print("-- Quyền")
expect("Người gán không xem được danh sách", call("GET", L, tok=A), 403); expect("Người duyệt không xem được cặp", pair(a, b, R1), 403); expect("Người gán không nối được", link(a, b, [("xe-1", "vat-7")], A), 403)
expect("Không mở được qua dự án khác", pair(a, b, M, st["project_a"]), 403)

print("-- Nối")
for n, links in (("khác lớp", [("xe-2", "vat-8")]), ("vật không có", [("xe-1", "khong-co")]), ("một vật nối hai lần", [("xe-1", "vat-7"), ("xe-1", "vat-9")])): expect(f"Từ chối {n}", link(a, b, links), 409, "INVALID_STATE")
expect("Một cặp hỏng thì không ghi cặp nào", link(a, b, [("xe-1", "vat-7"), ("xe-2", "vat-8")]), 409); check("Chưa có dòng nào", sql(f"SELECT COUNT(*) FROM vam_track_link WHERE left_task={a};") == "0")
check("Từ chối danh sách rỗng", link(a, b, [])[0] in (400, 422))
d = expect("Nối theo gợi ý và nối tay", link(a, b, [("xe-1", "vat-7"), ("xe-3", "vat-9")]), 201); check("Có hai liên kết, hết gợi ý", len(d["links"]) == 2 and not d["suggestions"] and all(x["problem"] is None for x in d["links"]), d["links"])
expect("Vật đã nối thì không nối thêm", link(a, b, [("xe-1", "vat-5")]), 409, "INVALID_STATE")
with ThreadPoolExecutor(4) as ex: codes = sorted(r[0] for r in ex.map(lambda _: link(a, b, [("xe-4", "vat-5")]), range(4)))
check("Bốn yêu cầu cùng lúc chỉ một yêu cầu ghi được", codes == [201, 409, 409, 409], codes)
check("Nhãn và phiên bản của hai việc không đổi", [rev(a), rev(b)] == before)

print("-- Gỡ")
last = pair(a, b)[1]["data"]["links"][-1]["link_id"]
expect("Người gán không gỡ được", call("POST", f"{L}/{last}/remove", tok=A), 403); d = expect("Gỡ một liên kết", call("POST", f"{L}/{last}/remove", tok=M), 200); check("Còn hai liên kết", len(d["links"]) == 2)
expect("Gỡ lại không lỗi", call("POST", f"{L}/{last}/remove", tok=M), 200); check("Dòng đã gỡ vẫn giữ người và lúc gỡ", sql(f"SELECT COUNT(*) FROM vam_track_link WHERE id={last} AND removed_by IS NOT NULL AND removed_at IS NOT NULL;") == "1")
expect("Nối lại sau khi gỡ", link(a, b, [("xe-4", "vat-5")]), 201)
lease = lock(b, A, "tab")[1]["data"]["lease_id"]; expect("Xóa một vật đã nối", patch(b, A, lease, [{"op": "delete", "scope": "track", "id": "r3", "base_rev": 1}]), 200)
d = pair(a, b)[1]["data"]; check("Liên kết báo vật bị thiếu", [x["problem"] for x in d["links"] if x["right_track"] == "vat-9"] == ["missing"], d["links"])

print("-- Tách, gộp vật đã nối")
to = lambda: sorted(x["left_track"] for x in pair(a, b)[1]["data"]["links"] if x["right_track"] == "vat-7"); w = lambda i: good("GET", f"/vam/v1/tasks/{a}/annotations", tok=A)["labels"][i]["rev"]
lease = lock(a, A, "tab")[1]["data"]["lease_id"]; at = lambda *k: {"op": "update", "id": "l1", "base_rev": w(0), "data": {"keyframes": [kf(*k)]}}
expect("Thêm mốc đầu cho xe-1", patch(a, A, lease, [at(40, 90)]), 200); check("Sửa thường không đổi liên kết", to() == ["xe-1"], to())
expect("Tách xe-1 ở khung 41", patch(a, A, lease, [{"op": "delete", "scope": "frame", "frame": 41, "id": "l1", "base_rev": w(0)}, one("l9", "xe-9", 41, 100)]), 200); check("Liên kết theo phần sát mép", to() == ["xe-9"], to())
expect("Gộp lại", patch(a, A, lease, [{"op": "delete", "scope": "track", "id": "l9", "base_rev": 1}, at(41, 100) | {"op": "restore_frame"}]), 200); check("Liên kết về mã cũ", to() == ["xe-1"], to())
for i, track in enumerate(("xe-1 ", " xe-1")): expect(f"Mã vật có khoảng trắng {'đầu' if i else 'cuối'} bị từ chối", patch(a, A, lease, [one("l10", track, 41, 700)]), 422, "INVALID_LABEL")

print("-- Hai người cùng tách vật ở hai bên")
p3, s3 = project("Noi track tranh nhau"); L3, L = L, f"/vam/v1/projects/{p3}/track-links"; wrong = []
c1 = task(s3, "box2d", 40, 41, [one("a1", "t1", 41, 100), one("a2", "t2", 41, 300)]); c2 = task(s3, "box2d", 42, 43, [one("b2", "p2", 42, 300), one("b1", "p1", 42, 100)])
expect("Nối hai vật, thứ tự nhãn hai bên ngược nhau", link(c1, c2, [("t1", "p1"), ("t2", "p2")]), 201); names = {"t1": "t1", "t2": "t2", "p1": "p1", "p2": "p2"}
hold = {t: lock(t, A, "tab")[1]["data"]["lease_id"] for t in (c1, c2)}
for i in range(10):
    # Mỗi bên thay cả hai vật bằng mã mới ở đúng chỗ cũ, như khi tách ở khung sát mép
    def swap(t, order, f):
        old = {x["track"]: x for x in good("GET", f"/vam/v1/tasks/{t}/annotations", tok=A)["labels"]}; v = rev(t)
        return t, v, [op for k in order for op in ({"op": "delete", "scope": "track", "id": old[names[k]]["id"], "base_rev": old[names[k]]["rev"]}, one(f"{k}-n{i}", f"{k}-{i}", f, 100 if k[1] == "1" else 300))]

    todo = [swap(c1, ("t1", "t2"), 41), swap(c2, ("p2", "p1"), 42)]
    with ThreadPoolExecutor(2) as ex: codes = [r[0] for r in ex.map(lambda x: patch(x[0], A, hold[x[0]], x[2], v=x[1]), todo)]
    names = {k: f"{k}-{i}" for k in names}; now = sorted((x["left_track"], x["right_track"]) for x in pair(c1, c2)[1]["data"]["links"])
    if codes != [200, 200] or now != [(names["t1"], names["p1"]), (names["t2"], names["p2"])]: wrong.append((i, codes, now)); break
check("10 lượt cùng lưu hai bên không khóa chết, liên kết đi đúng vật", not wrong, wrong or ""); L = L3

print("-- Hộp 3D: đoán vị trí theo bước đi cuối")
cube = lambda f, x: {"frame": f, "center": [x, 2.5, 0.75], "rotation": [1, 0, 0, 0], "occluded": False, "outside": False}
solid = lambda i, track, kfs: new(i, track, kfs, kind="box3d", data={"space": "ego", "size": [4.4, 1.8, 1.5], "excluded_frames": [], "keyframes": kfs})
c = task(seq, "box3d", 40, 41, [solid("a1", "di", [cube(40, 10), cube(41, 13)])])
e = task(seq, "box3d", 42, 43, [solid("b1", "xa", [cube(42, 13.5)]), solid("b2", "dung", [cube(42, 16)])])
d = expect("Xem cặp 3D", pair(c, e), 200); check("Chọn vật ở chỗ xe sẽ tới, không chọn vật gần chỗ cũ", offered(d) == [("di", "dung")], d["suggestions"])

print("-- Xuất và nhập")
ids = [accept(a), accept(b)]
j = expect("Xuất hai việc", call("POST", f"/vam/v1/projects/{pid}/exports", {"snapshot_ids": ids, "format": "vam"}, M), 202)["job_id"]
z = call("GET", f"/vam/v1/jobs/{j}/file", tok=M, plain=True)[1]; box = zipfile.ZipFile(io.BytesIO(z)); F = {n: box.read(n) for n in box.namelist()}; m = json.loads(F["manifest.json"])
sent = sorted((x["left"]["track"], x["right"]["track"]) for x in m["track_links"]); check("Gói có liên kết còn đủ hai vật, bỏ liên kết thiếu vật", sent == [("xe-1", "vat-7"), ("xe-4", "vat-5")], sent)
only = expect("Xuất một việc", call("POST", f"/vam/v1/projects/{pid}/exports", {"snapshot_ids": ids[:1], "format": "vam"}, M), 202)["job_id"]
check("Gói một việc không có liên kết", json.loads(zipfile.ZipFile(io.BytesIO(call("GET", f"/vam/v1/jobs/{only}/file", tok=M, plain=True)[1])).read("manifest.json"))["track_links"] == [])


def pack(change):
    x = json.loads(F["manifest.json"]); change(x); o = io.BytesIO()
    with zipfile.ZipFile(o, "w", zipfile.ZIP_DEFLATED) as out: [out.writestr(n, json.dumps(x).encode() if n == "manifest.json" else v) for n, v in F.items()]
    return o.getvalue()


load = lambda p, body, ok=False: call("POST", f"/vam/v1/projects/{p}/imports" + ("?confirm=true" if ok else ""), raw=body, head={"Content-Type": "application/zip"}, tok=M)
p2, _ = project("Nhap noi track"); near = f"/vam/v1/projects/{p2}/track-links"
r = load(p2, pack(lambda x: x["track_links"][0]["right"].update(track="khong-co"))); check("Gói có liên kết hỏng bị báo khi kiểm tra trước", r[0] >= 400 or not r[1]["data"]["report"]["valid"], r[1].get("message"))
r = load(p2, pack(lambda x: x.pop("track_links"))); check("Gói cũ chưa có liên kết vẫn đọc được", r[0] == 200 and r[1]["data"]["report"]["valid"], r[1].get("message"))
r = load(p2, z, True); check("Nhập gói", r[0] in (200, 201, 202), (r[0], r[1].get("message")))
got = [(x["left"]["task_id"], x["right"]["task_id"], x["linked"]) for x in good("GET", near, tok=M)]; check("Dự án mới có cặp việc với hai liên kết", len(got) == 1 and got[0][2] == 2, got)
now = good("GET", f"{near}/pair?left={got[0][0]}&right={got[0][1]}", tok=M)["links"]; check("Liên kết giống dự án cũ", sorted((x["left_track"], x["right_track"]) for x in now) == sent, now)
finish()
