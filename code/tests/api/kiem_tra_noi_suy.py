"""Nội suy hộp ảnh và hộp 3D giữa hai mốc, xóa một khung, bỏ mốc, đổi chế độ, xuất và nhập (TC-29 và mục 09, 10).

Đoạn mẫu chỉ có khung 40-43, nên khoảng ra khỏi cảnh và mốc hiện lại nằm trong bốn khung này. TC-28 cần dữ liệu thật, không thuộc bài này.
Chạy: python kiem_tra_noi_suy.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu>
"""
import json, math, sys, uuid
from concurrent.futures import ThreadPoolExecutor

from chung import P, call, check, expect, finish, good, kf, labels, lock, login, new, new_project, new_task, patch, rev, sql, step

WHO = ("quanly", "gan", "duyet1", "duyet2")
with ThreadPoolExecutor(4) as ex: T = dict(zip(WHO, ex.map(login, WHO)))
M, A, R1, R2 = (T[k] for k in WHO); team = [P[k]["id"] for k in WHO[1:]]; FRAMES = range(40, 44)
lease = lambda t: lock(t, A, "tab")[1]["data"]["lease_id"]
out = lambda f: {"frame": f, "occluded": False, "outside": True}
at = lambda t, i, f: next(x for x in call("GET", f"/vam/v1/tasks/{t}/annotations?frame={f}", tok=A)[1]["data"]["labels"] if x["id"] == i)
states = lambda t, i: {f: at(t, i, f)["state"] for f in FRAMES}
mode = lambda t, L, m, tok=None: call("PATCH", f"/vam/v1/tasks/{t}/box-mode", {"client_op": str(uuid.uuid4()), "lease_id": L, "task_rev": rev(t), "box_mode": m}, tok or A)
drop = lambda i, b, f: {"op": "delete", "scope": "frame", "id": i, "base_rev": b, "frame": f}
unkey = lambda i, b, f: {"op": "remove_keyframe", "id": i, "base_rev": b, "frame": f}
near = lambda a, b, e=1e-6: abs(a - b) <= e


def same(a, b): return a.keys() == b.keys() and all(all(near(p, q, 1e-9) for p, q in zip(a[k], b[k])) if isinstance(a[k], list) else a[k] == b[k] for k in a)
def geometry(k): return {x: v for x, v in k.items() if x != "frame"} if k else None


def rot(axis, degrees):
    h = math.radians(degrees) / 2; n = {"x": 1, "y": 2, "z": 3}[axis]; q = [math.cos(h), 0, 0, 0]; q[n] = math.sin(h); return q


def mul(a, b): return [a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3], a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2], a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1], a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]]
def angle(p, q): return math.degrees(2 * math.acos(min(1, abs(sum(a * b for a, b in zip(p, q))))))


def pose(yaw, x, y=0.0):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); return {"world_from_vehicle": [[c, -s, 0, x], [s, c, 0, y], [0, 0, 1, 0], [0, 0, 0, 1]]}


def local(p, w):
    m = p["world_from_vehicle"]; d = [w[i] - m[i][3] for i in range(3)]; return [sum(m[j][i] * d[j] for j in range(3)) for i in range(3)]


cube = lambda f, c, q, occ=False, **k: {"frame": f, "center": c, "rotation": q, "occluded": occ, "outside": False} | k
solid = lambda i, track, kfs, size=(4, 2, 2): new(i, track, kfs, kind="box3d", data={"space": "ego", "size": list(size), "excluded_frames": [], "keyframes": kfs})
ego = {40: pose(0, 0), 41: pose(10, 2, .5), 42: pose(25, 5, 1), 43: pose(40, 9, 3)}
pid, seq = new_project(M, "noi-suy", sys.argv[4])
for u, role in zip(team, ("annotator", "review1", "review2")): good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": u, "role": role, "active": True}, M)
def set_pose(f, p): sql(f"UPDATE vam_frame SET pose={'NULL' if p is None else chr(39) + json.dumps(p) + chr(39)} WHERE sequence_id={seq} AND idx={f};")
for f, p in ego.items(): set_pose(f, p)
t, m, c = (new_task(seq, k, M, team) for k in ("box2d", "mask2d", "box3d")); L, C = lease(t), lease(c)

print("-- Đổi chế độ")
expect("Tạo xe 17 với mốc 40 và 42", patch(t, A, L, [new("a17", "xe-17", [kf(40, 96, occ=True), kf(42, 100)])]), 200, "OK")
check("Gán tay thì khung 41 trống", states(t, "a17") == {40: "keyframe", 41: "unlabeled", 42: "keyframe", 43: "unlabeled"})
d = expect("Xem trước số hộp sẽ hiện", call("GET", f"/vam/v1/tasks/{t}/box-mode", tok=A), 200, "OK"); check("Hai hộp ở khung 41 và 43", d["interpolated_boxes"] == 2 and d["box_mode"] == "manual")
for name, r, s in (("Người duyệt", mode(t, L, "interpolate", R1), 403), ("Quản lý", mode(t, L, "interpolate", M), 403), ("Khóa sai", mode(t, "l-0", "interpolate"), 423), ("Chế độ lạ", mode(t, L, "track"), 400)): expect(f"{name} không đổi được", r, s)
expect("Việc mặt nạ không có chế độ này", mode(m, lease(m), "interpolate"), 400, "PARAM_ERROR")
v = rev(t); body = {"client_op": str(uuid.uuid4()), "lease_id": L, "task_rev": v, "box_mode": "interpolate"}; again = [call("PATCH", f"/vam/v1/tasks/{t}/box-mode", body, A) for _ in range(2)]
check("Bật nội suy, gửi lặp trả kết quả cũ và chỉ tăng một phiên bản", again[0][0] == 200 and again[0][1]["data"] == again[1][1]["data"] and rev(t) == v + 1, again[0][1].get("code"))
expect("Bật lần nữa bị từ chối", mode(t, L, "interpolate"), 409, "INVALID_STATE")
check("Lịch sử ghi lần đổi", [e["reason"] for e in call("GET", f"/vam/v1/tasks/{t}/events", tok=A)[1]["data"] if e["action"] == "box_mode"] == ["manual -> interpolate"])

print("-- Hộp ảnh")
x = at(t, "a17", 41); check("Khung 41 có x = 98 px, lấy cờ bị che của mốc trước", x["state"] == "interpolated" and near(x["data"]["x"], 98) and x["data"]["occluded"] is True and x["data"]["outside"] is False, x["data"])
x = at(t, "a17", 43); check("Sau mốc cuối giữ nguyên hộp và cờ của mốc đó", x["state"] == "interpolated" and x["data"] == labels(t, A)["a17"]["data"]["keyframes"][-1] | {"frame": 43}, x); check("Hộp được tính không thành mốc", [k["frame"] for k in labels(t, A)["a17"]["data"]["keyframes"]] == [40, 42])
whole = {x["id"]: x for x in call("GET", f"/vam/v1/tasks/{t}/annotations?interpolated=true", tok=A)[1]["data"]["labels"]}["a17"]; check("Đọc cả vật kèm danh sách hộp được tính", whole["interpolated"] == [at(t, "a17", f)["data"] for f in (41, 43)] and "interpolated" not in labels(t, A)["a17"])
sql(f"UPDATE vam_frame SET timestamp_us=1050000 WHERE sequence_id={seq} AND idx=41;"); check("Khung 41 ở 1.050.000 µs thì x = 97 px", near(at(t, "a17", 41)["data"]["x"], 97)); sql(f"UPDATE vam_frame SET timestamp_us=1100000 WHERE sequence_id={seq} AND idx=41;")
expect("Hộp xoay từ 350° sang 10°, và đa giác", patch(t, A, L, [new("r1", "xe-r", [kf(40) | {"rotation": 350}, kf(42) | {"rotation": 10}]),
    new("g1", "xe-g", [{"frame": f, "points": [[1, 1], [50, 1], [50, 50]], "occluded": False, "outside": False} for f in (40, 42)], kind="polygon2d")]), 200, "OK")
check("Quay theo cung ngắn, qua 0°", near(at(t, "r1", 41)["data"].get("rotation", 0) % 360, 0)); check("Đa giác giữ hình của mốc trước", all(at(t, "g1", f)["state"] == "interpolated" and at(t, "g1", f)["data"]["points"] == [[1, 1], [50, 1], [50, 50]] for f in (41, 43)))
expect("Hình một khung, vật bắt đầu ở 42", patch(t, A, L, [new("s1", None, [kf(41)]), new("n1", "xe-n1", [kf(42)])]), 200, "OK")
check("Hình một khung không sang khung khác", states(t, "s1") == {40: "unlabeled", 41: "keyframe", 42: "unlabeled", 43: "unlabeled"}, states(t, "s1")); check("Trước mốc đầu không có hộp", states(t, "n1") == {40: "unlabeled", 41: "unlabeled", 42: "keyframe", 43: "interpolated"} and at(t, "n1", 40)["reason"] == "no_keyframe", states(t, "n1"))
expect("Xóa khung 42 là mốc duy nhất", patch(t, A, L, [drop("n1", 1, 42)]), 200, "OK"); check("Chỉ khung 42 mất, 43 thành mốc cùng hình", states(t, "n1") == {40: "unlabeled", 41: "unlabeled", 42: "excluded", 43: "keyframe"} and at(t, "n1", 43)["data"] == kf(43), states(t, "n1"))

print("-- Ra khỏi cảnh và hiện lại")
expect("Rời cảnh ở 41, hiện lại ở 43", patch(t, A, L, [new("o1", "xe-o", [kf(40), out(41), kf(43, 200)]), new("o2", "xe-o2", [kf(40), out(42)])]), 200, "OK")
check("41 và 42 không có hộp, 43 hiện lại cùng mã", states(t, "o1") == {40: "keyframe", 41: "outside", 42: "outside", 43: "keyframe"}, states(t, "o1")); check("Giữ hộp tới sát mốc ra khỏi cảnh", at(t, "o2", 41)["data"] == kf(41) and states(t, "o2") == {40: "keyframe", 41: "interpolated", 42: "outside", 43: "outside"}, states(t, "o2"))

print("-- Xóa một khung và bỏ mốc")
r = expect("Xóa khung 41 đang được tính", patch(t, A, L, [drop("a17", 1, 41)]), 200, "OK"); check("Giữ hai mốc, không chốt thêm khung", r["changed"][0]["excluded_frames"] == [41] and r["changed"][0]["preserved_frames"] == [] and [k["frame"] for k in labels(t, A)["a17"]["data"]["keyframes"]] == [40, 42] and at(t, "a17", 41)["state"] == "excluded")
expect("Xóa lại khung đã xóa bị từ chối", patch(t, A, L, [drop("a17", 2, 41)]), 422, "INVALID_LABEL"); expect("Sửa thường vào khung đã xóa bị từ chối", patch(t, A, L, [{"op": "update", "id": "a17", "base_rev": 2, "data": {"keyframes": [kf(41)]}}]), 422, "INVALID_LABEL")
expect("Tạo vật có mốc 41 lệch đường thẳng", patch(t, A, L, [new("b1", "xe-b", [kf(40, 100), kf(41, 160, 90, 60, 50, True), kf(43, 200)])]), 200, "OK"); before = {f: geometry(at(t, "b1", f)["data"]) for f in FRAMES}
r = expect("Xóa mốc 41", patch(t, A, L, [drop("b1", 1, 41)]), 200, "OK"); after = {f: geometry(at(t, "b1", f)["data"]) for f in FRAMES}
check("Chốt khung 42 đang được tính", r["changed"][0]["preserved_frames"] == [42] and at(t, "b1", 42)["state"] == "keyframe", r["changed"][0]); check("Các khung khác giữ nguyên hình và cờ, 41 trống", after[41] is None and all(after[f] == before[f] for f in (40, 42, 43)), after)
expect("Tạo vật có mốc tay 41", patch(t, A, L, [new("k1", "xe-k", [kf(40, 96), kf(41, 150), kf(42, 100), out(43)])]), 200, "OK")
expect("Bỏ mốc 41 bằng K", patch(t, A, L, [unkey("k1", 1, 41)]), 200, "OK"); x = at(t, "k1", 41); check("Khung 41 được tính lại, không có dấu xóa", x["state"] == "interpolated" and near(x["data"]["x"], 98) and labels(t, A)["k1"]["data"]["excluded_frames"] == [])
for name, f in (("mốc đầu", 40), ("khung không có mốc", 41), ("mốc ra khỏi cảnh", 43)): expect(f"Không bỏ được {name}", patch(t, A, L, [unkey("k1", 2, f)]), 422, "INVALID_LABEL")
expect("Bỏ dấu ra khỏi cảnh ở 41 của xe o", patch(t, A, L, [drop("o1", 1, 41)]), 200, "OK"); check("Khung 42 được tính lại", at(t, "o1", 42)["state"] == "interpolated")
expect("Sửa hộp đang được tính", patch(t, A, L, [{"op": "update", "id": "k1", "base_rev": 2, "data": {"keyframes": [kf(41, 99)]}}]), 200, "OK"); check("Khung đó thành mốc", at(t, "k1", 41)["state"] == "keyframe" and at(t, "k1", 41)["data"]["x"] == 99)
expect("Bỏ mốc 42 đứng trước mốc ra khỏi cảnh", patch(t, A, L, [unkey("k1", 3, 42)]), 200, "OK"); check("Khung 42 giữ hộp của khung 41", at(t, "k1", 42)["state"] == "interpolated" and at(t, "k1", 42)["data"]["x"] == 99)

print("-- Hộp 3D")
P0, P1 = [20.0, 5.0, 1.0], [26.0, 8.0, 1.6]; Q0, Q1 = rot("z", 179), rot("z", -179); inv = lambda y: rot("z", -y); yaw = {40: 0, 41: 10, 42: 25, 43: 40}
q0, q1 = mul(inv(0), Q0), mul(inv(25), Q1); tilt = mul(rot("z", 30), rot("x", 20)); still = [local(ego[f], P0) for f in (40, 42)]
expect("Tạo ba hộp 3D", patch(c, A, C, [solid("z1", "xe-z", [cube(40, local(ego[40], P0), q0, True, size=[4, 2, 2]), cube(42, local(ego[42], P1), q1, size=[5, 2, 3])]),
    solid("z2", "xe-t", [cube(40, still[0], tilt), cube(42, still[1], [-a for a in mul(inv(25), tilt)])]), solid("z3", "xe-n", [cube(40, [10, 0, 0], rot("x", 90)), cube(42, [10, 0, 0], rot("x", 90)), out(43)])]), 200, "OK")
expect("Bật nội suy cho việc 3D", mode(c, C, "interpolate"), 200, "OK"); x = at(c, "z1", 41)["data"]; mid = local(ego[41], [(a + b) / 2 for a, b in zip(P0, P1)])
check("Tâm nội suy trong hệ thế giới rồi về xe", all(near(a, b) for a, b in zip(x["center"], mid)), [round(v, 4) for v in x["center"]]); turn = angle(mul(rot("z", 10), x["rotation"]), rot("z", 180)); check("Hướng 179° sang −179° đi qua 180°, lệch dưới 0,01°", turn < .01, f"{turn:.6f}°")
check("Kích thước nội suy từng chiều, giữ cờ bị che", all(near(a, b) for a, b in zip(x["size"], [4.5, 2, 2.5])) and x["occluded"] is True); check("Quaternion có độ dài 1", near(sum(v * v for v in x["rotation"]), 1, 1e-9))
y = at(c, "z2", 41)["data"]; check("Xe đứng yên khi xe quét chạy, q và −q vẫn giữ độ nghiêng", all(near(a, b) for a, b in zip(y["center"], local(ego[41], P0))) and angle(mul(rot("z", 10), y["rotation"]), tilt) < .01)
last = at(c, "z1", 43)["data"]; check("Sau mốc cuối hộp 3D đứng yên trong hệ thế giới", all(near(a, b) for a, b in zip(last["center"], local(ego[43], P1))) and last["size"] == [5, 2, 3])
set_pose(41, None); miss = at(c, "z1", 41); flat = [(a + b) / 2 for a, b in zip(local(ego[40], P0), local(ego[42], P1))]; check("Thiếu tư thế xe thì tính thẳng trong hệ xe", miss["state"] == "interpolated" and all(near(a, b) for a, b in zip(miss["data"]["center"], flat)), miss)
set_pose(41, {"world_from_vehicle": [[2, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]}); check("Tư thế sai coi như thiếu", all(near(a, b) for a, b in zip(at(c, "z1", 41)["data"]["center"], flat))); set_pose(41, ego[41])
expect("Thêm mốc 41 lệch và mốc 43", patch(c, A, C, [solid("z4", "xe-4", [cube(40, [10, 1, 0], rot("z", 5)), cube(41, [14, 3, 1], tilt), cube(43, [11, -2, 0], rot("z", 80))])]), 200, "OK"); before = at(c, "z4", 42)["data"]
r = expect("Xóa mốc 41 của hộp 3D", patch(c, A, C, [drop("z4", 1, 41)]), 200, "OK"); check("Khung 42 được chốt đúng hình cũ", r["changed"][0]["preserved_frames"] == [42] and same(at(c, "z4", 42)["data"], before) and at(c, "z4", 41)["state"] == "excluded", (before, at(c, "z4", 42)["data"]))

print("-- Góp ý, nghiệm thu, xuất và nhập")
shown = {(n, i, f): at(n, i, f) for n, ids in ((t, ("a17", "b1", "k1", "o1", "o2", "r1")), (c, ("z1", "z2", "z4"))) for i in ids for f in FRAMES}
snap = []
for n, l in ((t, L), (c, C)):
    expect(f"Nộp việc {n}", step(n, "submit", A, lease_id=l), 200, "OK")
    if n == t:
        r = call("POST", f"/vam/v1/tasks/{t}/issues", {"task_rev": rev(t), "client_op": str(uuid.uuid4()), "frame": 42, "label_id": "o1", "body": "Hộp được tính bị lệch"}, R1); pos = r[1]["data"].get("issue", r[1]["data"]).get("anchor", {}).get("position") if r[0] < 300 else None
        issues = call("GET", f"/vam/v1/tasks/{t}/issues", tok=R1)[1]["data"]["issues"]; check("Góp ý vào hộp được tính có vị trí", r[0] < 300 and issues[0]["anchor"].get("position") is not None, r[1].get("code"))
        for i in issues: call("POST", f"/vam/v1/issues/{i['issue_id']}/close", {"task_rev": rev(t), "client_op": str(uuid.uuid4()), "body": ""}, R1)
    expect("Duyệt vòng 1", step(n, "approve", R1), 200, "OK"); expect("Nghiệm thu", step(n, "approve", R2), 200, "OK"); snap.append(call("GET", f"/vam/v1/tasks/{n}/snapshots", tok=M)[1]["data"][-1]["snapshot_id"])
expect("Đã nghiệm thu thì không đổi chế độ", mode(t, L, "manual"), 423, "TASK_ACCEPTED")
job = expect("Xuất gói", call("POST", f"/vam/v1/projects/{pid}/exports", {"snapshot_ids": snap, "format": "vam"}, M), 202, "OK"); z = call("GET", f"/vam/v1/jobs/{job['job_id']}/file", tok=M, plain=True)[1]
other, _ = new_project(M, "noi-suy-nhap", sys.argv[4]); two = int(sql(f"SELECT id FROM vam_sequence WHERE project_id={other};"))
for f, p in ego.items(): sql(f"UPDATE vam_frame SET pose='{json.dumps(p)}' WHERE sequence_id={two} AND idx={f};")
r = call("POST", f"/vam/v1/projects/{other}/imports?confirm=true", raw=z, head={"Content-Type": "application/zip"}, tok=M); check("Nhập vào dự án khác", r[0] == 202, f"HTTP {r[0]} {r[1].get('code')} {str(r[1].get('message'))[:120]}")
got = [x.split("\t") for x in sql(f"SELECT id, kind, box_mode FROM vam_task WHERE sequence_id={two} ORDER BY id;").split("\n") if x]; back = {k: int(i) for i, k, _ in got}; check("Hai việc giữ chế độ nội suy", {b for _, _, b in got} == {"interpolate"} and set(back) == {"box2d", "box3d"}, got)
read = lambda n, i, f: next(x for x in call("GET", f"/vam/v1/tasks/{n}/annotations?frame={f}", tok=M)[1]["data"]["labels"] if x["id"] == i)
bad = [(i, f) for (n, i, f), x in shown.items() if back and (lambda y: (y["state"], y["data"]) != (x["state"], x["data"]))(read(back["box2d" if n == t else "box3d"], i, f))]
check("Mọi khung sau khi nhập giống trước khi xuất, khung đã xóa vẫn trống", back and not bad, bad)
finish()
