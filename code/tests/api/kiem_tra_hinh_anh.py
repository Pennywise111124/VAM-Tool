"""Các hình khác hộp trong việc 2D: đa giác có lỗ, đường, điểm, elip, hộp khối trên ảnh, thẻ khung, hộp xoay.

Lưu, sửa, xóa, gộp và tách vật, góp ý, nghiệm thu, xuất, nhập, đọc lại.
Chạy: python kiem_tra_hinh_anh.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu>
"""
import copy, hashlib, io, json, sys, zipfile
from concurrent.futures import ThreadPoolExecutor

from chung import P, call, check, expect, finish, kf, labels, lock, login, new, new_project, new_task, patch, rev, st, step

WHO = ("quanly", "gan", "duyet1", "duyet2")
with ThreadPoolExecutor(4) as ex: T = dict(zip(WHO, ex.map(login, WHO)))
M, A, R1, R2 = (T[k] for k in WHO); team = [P[k]["id"] for k in WHO[1:]]
lease = lambda t: lock(t, A, "tab")[1]["data"]["lease_id"]
flags = {"occluded": False, "outside": False}
SHAPES = {
    "polygon2d": {"points": [[100, 80], [200, 80], [200, 180.5], [100, 180]], "holes": [[[120, 100], [140, 100], [140, 120]]]},
    "polyline2d": {"points": [[10, 300], [200, 310.25], [400, 390]]},
    "points2d": {"points": [[50, 60], [70, 65]]},
    "ellipse2d": {"cx": 300, "cy": 200, "rx": 40, "ry": 25.5, "rotation": 30},
    "cuboid2d": {"points": [[100, 100], [200, 100], [200, 200], [100, 200], [130, 80], [230, 80], [230, 180], [130, 180]]},
    "tag2d": {},
    "box2d": {"x": 96, "y": 80, "w": 80, "h": 60, "rotation": 45},
}
shape = lambda kind, frame, **k: {"frame": frame} | copy.deepcopy(SHAPES[kind]) | flags | k
make = lambda i, kind, track, kfs, **k: new(i, track, kfs, kind=kind, **k)
update = lambda i, base, k, o="update": {"op": o, "id": i, "base_rev": base, "data": {"keyframes": [k]}}
drop = lambda i, base, frame=None: {"op": "delete", "id": i, "base_rev": base, "scope": "track" if frame is None else "frame"} | ({} if frame is None else {"frame": frame})

print("-- Lưu và đọc lại")
seq = st["sequence"]; t = new_task(seq, "box2d", M, team); L = lease(t)
out = {"frame": 43, "occluded": False, "outside": True}
r = expect("Lưu bảy loại hình trong một lần, cùng một vật", patch(t, A, L, [make(k, k, "xe-17", [shape(k, 40), shape(k, 42, occluded=True), out]) for k in SHAPES]), 200, "OK")
got = labels(t, A)
for k in SHAPES: check(f"{k} đọc lại nguyên vẹn", got[k]["kind"] == k and got[k]["data"]["keyframes"] == [shape(k, 40), shape(k, 42, occluded=True), out], got[k]["data"]["keyframes"][0])
one = {x["id"]: x for x in call("GET", f"/vam/v1/tasks/{t}/annotations?frame=42", tok=A)[1]["data"]["labels"]}
check("Đọc riêng khung 42", all(one[k]["state"] == "keyframe" and one[k]["data"]["occluded"] for k in SHAPES))

print("-- Sửa, xóa khung, khôi phục")
moved = shape("polygon2d", 40, points=[[0, 0], [640, 0], [640, 400]]); moved.pop("holes")
expect("Sửa đa giác, bỏ lỗ", patch(t, A, L, [update("polygon2d", 1, moved)]), 200, "OK"); check("Đa giác mới không còn lỗ", labels(t, A)["polygon2d"]["data"]["keyframes"][0] == moved)
expect("Xóa đường ở khung 42", patch(t, A, L, [drop("polyline2d", 1, 42)]), 200, "OK"); check("Khung 42 vào danh sách xóa", labels(t, A)["polyline2d"]["data"]["excluded_frames"] == [42])
expect("Khôi phục đường ở khung 42", patch(t, A, L, [update("polyline2d", 2, shape("polyline2d", 42), "restore_frame")]), 200, "OK"); check("Danh sách xóa đã trống", labels(t, A)["polyline2d"]["data"]["excluded_frames"] == [])
expect("Bản sửa cũ bị từ chối", patch(t, A, L, [update("polygon2d", 1, moved)]), 409, "STALE_REV")

print("-- Gộp và tách vật trong một lần lưu")
expect("Hai đa giác của hai vật", patch(t, A, L, [make("p1", "polygon2d", "xe-1", [shape("polygon2d", 40)]), make("p2", "polygon2d", "xe-2", [shape("polygon2d", 41), shape("polygon2d", 42)])]), 200, "OK")
expect("Gộp p2 vào p1", patch(t, A, L, [update("p1", 1, shape("polygon2d", 41)), update("p1", 1, shape("polygon2d", 42)), drop("p2", 1)]), 200, "OK")
got = labels(t, A); check("p1 có đủ ba khung, p2 đã mất", [k["frame"] for k in got["p1"]["data"]["keyframes"]] == [40, 41, 42] and "p2" not in got)
expect("Tách p1 từ khung 42", patch(t, A, L, [drop("p1", 2, 42), make("p3", "polygon2d", "xe-3", [shape("polygon2d", 42)])]), 200, "OK")
got = labels(t, A); check("p1 giữ 40 và 41, p3 giữ 42", [k["frame"] for k in got["p1"]["data"]["keyframes"]] == [40, 41] and [k["frame"] for k in got["p3"]["data"]["keyframes"]] == [42])

print("-- Xóa khung có cờ ra khỏi cảnh")
expect("Hộp có khung 43 ngoài cảnh", patch(t, A, L, [make("o1", "box2d", "xe-4", [shape("box2d", 40), out])]), 200, "OK")
expect("Khung không có mốc thì từ chối xóa", patch(t, A, L, [drop("o1", 1, 41)]), 422, "INVALID_LABEL")
expect("Xóa khung 43", patch(t, A, L, [drop("o1", 1, 43)]), 200, "OK"); d = labels(t, A)["o1"]["data"]; check("Còn khung 40, khung 43 vào danh sách xóa", [k["frame"] for k in d["keyframes"]] == [40] and d["excluded_frames"] == [43])

print("-- Từ chối dữ liệu sai")
v = rev(t); many = [[i % 600, i // 600] for i in range(5001)]
bad = {
    "đa giác hai đỉnh": ("polygon2d", {"points": [[1, 1], [2, 2]]}), "đa giác ba đỉnh thẳng hàng": ("polygon2d", {"points": [[1, 1], [2, 2], [3, 3]]}),
    "đa giác ra ngoài ảnh": ("polygon2d", {"points": [[1, 1], [900, 1], [1, 50]]}), "lỗ hai đỉnh": ("polygon2d", {"holes": [[[1, 1], [2, 2]]]}),
    "lỗ không phải danh sách": ("polygon2d", {"holes": "x"}), "đỉnh có ba số": ("polygon2d", {"points": [[1, 1, 1], [5, 1, 1], [5, 5, 1]]}), "đỉnh là chữ": ("polygon2d", {"points": [["a", 1], [5, 1], [5, 5]]}),
    "quá 5000 đỉnh": ("polyline2d", {"points": many}), "đường một đỉnh lặp lại": ("polyline2d", {"points": [[1, 1], [1, 1]]}), "điểm rỗng": ("points2d", {"points": []}),
    "điểm ngoài ảnh": ("points2d", {"points": [[-5, 1]]}), "đường có lỗ": ("polyline2d", {"holes": []}), "hộp khối bảy góc": ("cuboid2d", {"points": SHAPES["cuboid2d"]["points"][:7]}),
    "elip bán kính 0": ("ellipse2d", {"rx": 0}), "elip tâm ngoài ảnh": ("ellipse2d", {"cx": 700}), "góc xoay 360": ("ellipse2d", {"rotation": 360}), "hộp xoay tâm ngoài ảnh": ("box2d", {"x": 630}),
    "thẻ có hình": ("tag2d", {"points": [[1, 1]]}), "thiếu cờ che": ("points2d", {"occluded": None}),
}
for name, (kind, change) in bad.items(): expect(name, patch(t, A, L, [make("sai", kind, "xe-9", [shape(kind, 40, **change)])]), 422, "INVALID_LABEL")
expect("Hai đa giác cùng một vật và camera", patch(t, A, L, [make("sai", "polygon2d", "xe-17", [shape("polygon2d", 41)])]), 422, "INVALID_LABEL")
expect("Loại không có", patch(t, A, L, [make("sai", "hinh-la", "xe-9", [shape("points2d", 40)])]), 422, "INVALID_LABEL")
expect("Việc 2D không nhận hộp 3D", patch(t, A, L, [make("sai", "box3d", "xe-9", [shape("points2d", 40)])]), 422, "INVALID_LABEL")
check("Mọi lần sai không đổi phiên bản", rev(t) == v and "sai" not in labels(t, A), v)
for other in ("mask2d", "box3d"):
    o = new_task(seq, other, M, team); expect(f"Việc {other} không nhận đa giác", patch(o, A, lease(o), [make("sai", "polygon2d", "xe-9", [shape("polygon2d", 40)])]), 422, "INVALID_LABEL")

print("-- Góp ý, nghiệm thu, xuất và nhập")
assert step(t, "submit", A, lease_id=L)[0] == 200
r = call("GET", f"/vam/v1/tasks/{t}/annotations", tok=R1); check("Người duyệt đọc được mọi hình", set(SHAPES) <= {x["id"] for x in r[1]["data"]["labels"]})
step(t, "approve", R1); snap = step(t, "approve", R2)[1]["data"]["snapshot"]["snapshot_id"]
r = expect("Xuất gói", call("POST", f"/vam/v1/projects/{st['project_a']}/exports", {"snapshot_ids": [snap], "format": "vam"}, M), 202, "OK")
z = call("GET", f"/vam/v1/jobs/{r['job_id']}/file", tok=M, plain=True)[1]; f = zipfile.ZipFile(io.BytesIO(z)); F = {n: f.read(n) for n in f.namelist()}
rows = [json.loads(x) for x in F["labels.jsonl"].decode().splitlines()]; check("Gói có đủ bảy loại", {x["kind"] for x in rows} == set(SHAPES), len(rows))
C, _ = new_project(M, "Dự án hình ảnh", sys.argv[4]); load = lambda b, ok: call("POST", f"/vam/v1/projects/{C}/imports" + ("?confirm=true" if ok else ""), raw=b, head={"Content-Type": "application/zip"}, tok=M)


def pack(change):
    x = copy.deepcopy(rows); change({r["id"]: r for r in x}); G = F | {"labels.jsonl": "\n".join(json.dumps(r) for r in x).encode()}; m = json.loads(G["manifest.json"])
    m["files"] = [{"path": n, "size": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in G.items() if n != "manifest.json"]; o = io.BytesIO()
    with zipfile.ZipFile(o, "w") as w: [w.writestr(n, b) for n, b in (G | {"manifest.json": json.dumps(m).encode()}).items()]
    return o.getvalue()


expect("Gói có đa giác ngoài ảnh bị từ chối", load(pack(lambda d: d["polygon2d"]["data"]["keyframes"][0].update(points=[[0, 0], [9999, 0], [0, 9]])), True), 422, "INVALID_LABEL")
expect("Gói có loại hình lạ bị từ chối", load(pack(lambda d: d["tag2d"].update(kind="hinh-la")), True), 422, "INVALID_LABEL")
r = expect("Nhập vào dự án trống", load(z, True), 202, "OK"); n = r["report"]["tasks"][0]["task_id"]; check("Nhập không có cảnh báo", r["report"]["warnings"] == [])
check("Nhãn ở dự án mới giống hệt nguồn", labels(n, M) == labels(t, M))
finish()
