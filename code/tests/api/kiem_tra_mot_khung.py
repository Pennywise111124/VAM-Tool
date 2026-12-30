"""Hình một khung (không có mã vật) và vật theo dõi: lưu, sửa, chuyển sang theo dõi, nội suy, xuất và nhập (mục 08, 09).

Chạy: python kiem_tra_mot_khung.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu>
"""
import hashlib, io, json, sys, uuid, zipfile

from chung import P, call, check, expect, finish, good, kf, labels, lock, login, new, new_project, new_task, patch, rev, step

M, A, R1, R2 = (login(k) for k in ("quanly", "gan", "duyet1", "duyet2")); team = [P[k]["id"] for k in ("gan", "duyet1", "duyet2")]
lease = lambda t: lock(t, A, "tab")[1]["data"]["lease_id"]
one = lambda i, kfs, **k: {x: y for x, y in new(i, None, kfs, **k).items() if x != "track"}
upd = lambda i, b, **k: {"op": "update", "id": i, "base_rev": b} | k
at = lambda f, x=96: {"data": {"keyframes": [kf(f, x)]}}
out = {"frame": 42, "occluded": False, "outside": True}
pid, seq = new_project(M, "mot-khung", sys.argv[4])
for u, role in zip(team, ("annotator", "review1", "review2")): good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": u, "role": role, "active": True}, M)
t, c = new_task(seq, "box2d", M, team), new_task(seq, "box3d", M, team); L, C = lease(t), lease(c)

print("-- Tạo và sửa")
expect("Hai hộp một khung và một xe theo dõi", patch(t, A, L, [one("m1", [kf(41)]), one("m2", [kf(41, 300)]), new("a17", "xe-17", [kf(40), kf(42, 100)])]), 200, "OK")
x = labels(t, A); check("Hình một khung không có mã vật", x["m1"]["track"] is None and x["m2"]["track"] is None and x["a17"]["track"] == "xe-17")
expect("Sửa hộp tại chỗ", patch(t, A, L, [upd("m1", 1, **at(41, 120))]), 200, "OK")
v = rev(t); full = labels(t, A)
bad = {"tạo với hai mốc": [one("m9", [kf(40), kf(41)])], "tạo ở mốc ngoài cảnh": [one("m9", [out])], "thêm mốc khung khác": [upd("m1", 2, **at(42))], "đổi mã xe đang theo dõi": [upd("a17", 1, track="xe-20")],
       "mã vật trống": [upd("m1", 2, track=" ")], "lấy mã của xe đã có": [upd("m1", 2, track="xe-17")], "bỏ mốc duy nhất": [{"op": "remove_keyframe", "id": "m1", "base_rev": 2, "frame": 41}], "xóa khung duy nhất": [{"op": "delete", "scope": "frame", "id": "m1", "base_rev": 2, "frame": 41}]}
for name, ops in bad.items(): expect(f"Từ chối: {name}", patch(t, A, L, ops), 422, "INVALID_LABEL")
check("Mọi lần sai không đổi gì", labels(t, A) == full and rev(t) == v)
expect("Hộp 3D một khung", patch(c, A, C, [one("k1", None, kind="box3d", data={"space": "ego", "size": [4, 2, 2], "keyframes": [{"frame": 40, "center": [9, 1, 1], "rotation": [1, 0, 0, 0], "occluded": False, "outside": False}]})]), 200, "OK")

print("-- Nội suy")
good("PATCH", f"/vam/v1/tasks/{t}/box-mode", {"client_op": str(uuid.uuid4()), "lease_id": L, "task_rev": rev(t), "box_mode": "interpolate"}, A)
seen = lambda: {x["id"]: [k["frame"] for k in x["interpolated"]] for x in call("GET", f"/vam/v1/tasks/{t}/annotations?interpolated=true", tok=A)[1]["data"]["labels"]}
check("Chỉ xe theo dõi được tính ở khung 41 và 43", seen() == {"a17": [41, 43], "m1": [], "m2": []}, seen())
expect("Chuyển sang theo dõi và thêm mốc trong một lần lưu", patch(t, A, L, [upd("m1", 2, track="xe-21"), upd("m1", 2, **at(43, 200))]), 200, "OK")
x = labels(t, A)["m1"]; check("Có mã vật và hai mốc, tăng một phiên bản", x["track"] == "xe-21" and [k["frame"] for k in x["data"]["keyframes"]] == [41, 43] and x["rev"] == 3)
check("Giờ được nội suy ở khung 42", seen()["m1"] == [42], seen())

print("-- Nghiệm thu, xuất và nhập")
assert step(t, "submit", A, lease_id=L)[0] == 200
step(t, "approve", R1); snap = step(t, "approve", R2)[1]["data"]["snapshot"]["snapshot_id"]
r = expect("Xuất gói", call("POST", f"/vam/v1/projects/{pid}/exports", {"snapshot_ids": [snap], "format": "vam"}, M), 202, "OK")
z = call("GET", f"/vam/v1/jobs/{r['job_id']}/file", tok=M, plain=True)[1]; f = zipfile.ZipFile(io.BytesIO(z)); F = {n: f.read(n) for n in f.namelist()}
rows = [json.loads(x) for x in F["labels.jsonl"].decode().splitlines()]; check("Gói giữ hình một khung không có mã vật", {x["id"]: x.get("track") for x in rows} == {"m1": "xe-21", "m2": None, "a17": "xe-17"})
N, _ = new_project(M, "mot-khung-nhap", sys.argv[4]); load = lambda b: call("POST", f"/vam/v1/projects/{N}/imports?confirm=true", raw=b, head={"Content-Type": "application/zip"}, tok=M)


def pack():
    G = F | {"labels.jsonl": "\n".join(json.dumps(r | ({"track": None} if r["id"] == "a17" else {})) for r in rows).encode()}; m = json.loads(G["manifest.json"])
    m["files"] = [{"path": n, "size": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in G.items() if n != "manifest.json"]; o = io.BytesIO()
    with zipfile.ZipFile(o, "w") as w: [w.writestr(n, b) for n, b in (G | {"manifest.json": json.dumps(m).encode()}).items()]
    return o.getvalue()


expect("Gói có hai mốc mà thiếu mã vật bị từ chối", load(pack()), 422, "INVALID_LABEL")
r = expect("Nhập vào dự án trống", load(z), 202, "OK"); n = r["report"]["tasks"][0]["task_id"]; check("Nhãn ở dự án mới giống hệt nguồn", labels(n, M) == labels(t, M))
finish()
