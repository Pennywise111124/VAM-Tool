"""Thuộc tính của lớp, thứ tự trước sau và nhóm: khai báo, lưu, nội suy, đổi lớp, xuất và nhập (mục 08, 09).

Chạy: python kiem_tra_thuoc_tinh.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu>
"""
import io, json, sys, uuid, zipfile

from PIL import Image

from chung import P, call, check, expect, finish, good, kf, labels, lock, login, new, new_project, new_task, patch, rev, step

M, A, R1, R2 = (login(k) for k in ("quanly", "gan", "duyet1", "duyet2")); team = [P[k]["id"] for k in ("gan", "duyet1", "duyet2")]
lease = lambda t: lock(t, A, "tab")[1]["data"]["lease_id"]
pid, seq = new_project(M, "thuoc-tinh", sys.argv[4], ("vehicle", "pedestrian"))
for u, role in zip(team, ("annotator", "review1", "review2")): good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": u, "role": role, "active": True}, M)
put = lambda key, attrs, tok=M, p=pid: call("PUT", f"/vam/v1/projects/{p}/classes/{key}/attributes", {"attributes": attrs}, tok)
declared = lambda key, p=pid: {a["key"]: a for c in call("GET", f"/vam/v1/projects/{p}/classes", tok=M)[1]["data"]["classes"] if c["key"] == key for a in c["attributes"]}
MAU = {"key": "mau", "name": "Màu", "type": "select", "mutable": False, "options": ["Đỏ", "Xanh"]}
DEN = {"key": "den_phanh", "name": "Đèn phanh", "type": "checkbox", "mutable": True}
CHO = {"key": "so_cho", "name": "Số chỗ", "type": "number", "mutable": False, "options": {"min": 1, "max": 50, "step": 1}}
BIEN = {"key": "bien_so", "name": "Biển số", "type": "text", "mutable": False}
HUONG = {"key": "huong", "name": "Hướng", "type": "radio", "mutable": True, "options": ["Trước", "Sau"], "default": "Sau"}

print("-- Khai báo")
expect("Người gán không khai báo được", put("vehicle", [MAU], A), 403, "FORBIDDEN")
expect("Khai báo năm loại cho Xe", put("vehicle", [MAU, DEN, CHO, BIEN, HUONG]), 200, "OK")
d = declared("vehicle"); check("Đọc lại đúng thứ tự và mặc định", [(k, v["default"]) for k, v in d.items()] == [("mau", "Đỏ"), ("den_phanh", False), ("so_cho", 1), ("bien_so", ""), ("huong", "Sau")], d)
bad = {"mã sai": MAU | {"key": "Màu"}, "loại lạ": MAU | {"type": "color"}, "không có lựa chọn": MAU | {"options": []}, "lựa chọn trùng": MAU | {"options": ["a", "a"]}, "mặc định ngoài lựa chọn": MAU | {"default": "Tím"},
       "số thiếu khoảng": CHO | {"options": None}, "khoảng ngược": CHO | {"options": {"min": 5, "max": 1, "step": 1}}, "thiếu mutable": {k: v for k, v in MAU.items() if k != "mutable"}, "trường lạ": MAU | {"mau_sac": 1}}
for name, item in bad.items(): expect(f"Từ chối: {name}", put("cyclist", [item]), 400, "PARAM_ERROR")
expect("Hai thuộc tính trùng tên", put("cyclist", [MAU, MAU | {"key": "mau2"}]), 400, "PARAM_ERROR"); expect("Lớp không có", put("voi", [MAU]), 400, "PARAM_ERROR")
expect("Không đổi loại", put("vehicle", [MAU | {"type": "radio"}, DEN, CHO, BIEN, HUONG]), 409, "INVALID_STATE")
expect("Không bớt lựa chọn", put("vehicle", [MAU | {"options": ["Đỏ"]}, DEN, CHO, BIEN, HUONG]), 409, "INVALID_STATE")
expect("Thêm lựa chọn và đổi tên được", put("vehicle", [MAU | {"name": "Màu xe", "options": ["Đỏ", "Xanh", "Trắng"]}, DEN, CHO, BIEN, HUONG]), 200, "OK")
expect("Khai báo cho Người đi bộ", put("pedestrian", [MAU | {"options": ["Xanh"]}, DEN]), 200, "OK")

print("-- Hai người cùng sửa")
base = lambda: next(c["attributes"] for c in call("GET", f"/vam/v1/projects/{pid}/classes", tok=M)[1]["data"]["classes"] if c["key"] == "vehicle")
since = lambda old, attrs: call("PUT", f"/vam/v1/projects/{pid}/classes/vehicle/attributes", {"attributes": attrs, "base": old}, M)
old = base(); expect("Người thứ nhất lưu từ bản đang có", since(old, old), 200, "OK"); more = old + [{"key": "toc_do", "name": "Tốc độ", "type": "number", "mutable": False, "options": {"min": 0, "max": 1.5, "step": 0.5}}]
expect("Thêm một thuộc tính", since(old, more), 200, "OK"); expect("Người thứ hai còn giữ bản cũ thì bị từ chối", since(old, old), 409, "INVALID_STATE")
check("Thuộc tính của người thứ nhất còn dùng", declared("vehicle")["toc_do"]["active"]); js = json.loads(json.dumps(base()).replace("1.0", "1")); expect("Số 1.0 trình duyệt gửi thành 1 vẫn là một bản", since(js, old), 200, "OK")
check("Trả về như trước, chỉ ẩn thuộc tính vừa thêm", not declared("vehicle")["toc_do"]["active"])

print("-- Hộp 2D")
t, m, c = (new_task(seq, k, M, team) for k in ("box2d", "mask2d", "box3d")); L, K, C = lease(t), lease(m), lease(c)
box = lambda i, track, kfs, **k: new(i, track, kfs, data={"camera": "FRONT", "excluded_frames": [], "keyframes": kfs} | k)
expect("Lưu đủ thuộc tính, thứ tự, nhóm", patch(t, A, L, [box("a17", "xe-17", [kf(40) | {"attributes": {"den_phanh": True, "huong": "Trước"}, "z": 2}, kf(42, 100) | {"attributes": {"den_phanh": False}}], attributes={"mau": "Xanh", "so_cho": 7, "bien_so": "30A-123.45"}, group=1), box("a18", "xe-18", [kf(40, 300) | {"z": 0}], group=1)]), 200, "OK")
x = labels(t, A); k = {f["frame"]: f for f in x["a17"]["data"]["keyframes"]}
check("Đọc lại đúng giá trị", x["a17"]["data"]["attributes"] == {"mau": "Xanh", "so_cho": 7, "bien_so": "30A-123.45"} and k[40]["attributes"] == {"den_phanh": True, "huong": "Trước"} and k[40]["z"] == 2 and x["a17"]["data"]["group"] == x["a18"]["data"]["group"] == 1, x["a17"])
check("Thứ tự 0 và nhãn không thuộc tính giữ gọn", "z" not in x["a18"]["data"]["keyframes"][0] and "attributes" not in x["a18"]["data"])
up = lambda i, b, **d: {"op": "update", "id": i, "base_rev": b, "data": d}
v = rev(t); full = labels(t, A)
bad = {"giá trị ngoài lựa chọn": up("a17", 1, attributes={"mau": "Tím"}), "số ngoài khoảng": up("a17", 1, attributes={"so_cho": 90}), "sai kiểu": up("a17", 1, keyframes=[kf(40) | {"attributes": {"den_phanh": "có"}}]), "thuộc tính lạ": up("a17", 1, attributes={"tuoi": 5}),
       "thuộc tính theo khung đặt ở nhãn": up("a17", 1, attributes={"den_phanh": True}), "thuộc tính cố định đặt ở mốc": up("a17", 1, keyframes=[kf(40) | {"attributes": {"mau": "Đỏ"}}]), "nhóm 0": up("a17", 1, group=0), "thứ tự lẻ": up("a17", 1, keyframes=[kf(40) | {"z": 1.5}])}
for name, o in bad.items(): expect(f"Từ chối: {name}", patch(t, A, L, [o]), 422, "INVALID_LABEL")
check("Mọi lần sai không đổi gì", labels(t, A) == full and rev(t) == v)
expect("Chỉ sửa thuộc tính và bỏ nhóm, không gửi mốc", patch(t, A, L, [up("a17", 1, attributes={"mau": "Trắng"}, group=None)]), 200, "OK")
x = labels(t, A)["a17"]; check("Thay cả bộ thuộc tính của nhãn, mốc giữ nguyên", x["data"]["attributes"] == {"mau": "Trắng"} and "group" not in x["data"] and x["data"]["keyframes"] == full["a17"]["data"]["keyframes"] and x["rev"] == 2)
expect("Thêm mốc 41 không kèm thuộc tính", patch(t, A, L, [up("a17", 2, keyframes=[kf(41, 98)])]), 200, "OK")
k = {f["frame"]: f for f in labels(t, A)["a17"]["data"]["keyframes"]}; check("Mốc mới giữ giá trị đang có hiệu lực", k[41]["attributes"] == k[40]["attributes"] and k[41]["z"] == 2, k[41])

print("-- Nội suy")
expect("Bỏ mốc 41", patch(t, A, L, [{"op": "remove_keyframe", "id": "a17", "base_rev": 3, "frame": 41}]), 200, "OK")
good("PATCH", f"/vam/v1/tasks/{t}/box-mode", {"client_op": str(uuid.uuid4()), "lease_id": L, "task_rev": rev(t), "box_mode": "interpolate"}, A)
i = next(x for x in call("GET", f"/vam/v1/tasks/{t}/annotations?interpolated=true", tok=A)[1]["data"]["labels"] if x["id"] == "a17")["interpolated"][0]
check("Hộp tự tính mang giá trị của mốc trước", i["frame"] == 41 and i["attributes"] == {"den_phanh": True, "huong": "Trước"} and i["z"] == 2, i)
f = next(x for x in call("GET", f"/vam/v1/tasks/{t}/annotations?frame=41", tok=A)[1]["data"]["labels"] if x["id"] == "a17"); check("Đọc theo khung có cả thuộc tính của nhãn", f["attributes"] == {"mau": "Trắng"} and f["data"]["z"] == 2)
expect("Đổi lớp", patch(t, A, L, [{"op": "update", "id": "a17", "base_rev": 4, "class": "pedestrian"}]), 200, "OK")
x = labels(t, A)["a17"]["data"]; check("Giữ giá trị lớp mới cũng có, bỏ phần còn lại", "attributes" not in x and x["keyframes"][0]["attributes"] == {"den_phanh": True}, x)

print("-- Hộp 3D và mặt nạ")
b3 = lambda **k: {"op": "create", "base_rev": 0, "id": "b17", "kind": "box3d", "class": "vehicle", "track": "xe-17", "source": "manual", "data": {"space": "ego", "size": [4, 2, 2], "attributes": {"mau": "Đỏ"}, "group": 3, "keyframes": [{"frame": 40, "center": [9, 1, 1], "rotation": [1, 0, 0, 0], "occluded": False, "outside": False} | k]}}
expect("3D không có thứ tự trước sau", patch(c, A, C, [b3(z=1)]), 422, "INVALID_LABEL"); expect("3D có thuộc tính và nhóm", patch(c, A, C, [b3(attributes={"den_phanh": True})]), 200, "OK")
png = io.BytesIO(); im = Image.new("L", (640, 400)); im.paste(255, (10, 10, 60, 60)); im.save(png, "PNG")
up_id = good("PUT", f"/vam/v1/tasks/{m}/uploads/m17.png", raw=png.getvalue(), head={"Content-Type": "image/png", "X-VAM-Lease-Id": K}, tok=A)["upload_id"]
expect("Mặt nạ có thuộc tính, thứ tự, nhóm", patch(m, A, K, [{"op": "create", "base_rev": 0, "id": "m17", "kind": "mask2d", "frame": 42, "class": "vehicle", "track": "xe-17", "source": "manual", "data": {"camera": "FRONT", "width": 640, "height": 400, "upload_id": up_id, "attributes": {"mau": "Xanh", "den_phanh": True}, "group": 2, "z": -1}}]), 200, "OK")
expect("Sửa riêng thuộc tính của mặt nạ", patch(m, A, K, [up("m17", 1, attributes={"mau": "Đỏ"}, z=4)]), 200, "OK")
x = labels(m, A)["m17"]; check("Hình mặt nạ giữ nguyên", x["data"]["attributes"] == {"mau": "Đỏ"} and x["data"]["z"] == 4 and x["data"]["group"] == 2 and x["data"]["sha256"] and x["rev"] == 2)

print("-- Ẩn thuộc tính, xuất và nhập")
expect("Bỏ thuộc tính Màu khỏi danh sách", put("vehicle", [DEN, CHO, BIEN, HUONG]), 200, "OK"); d = declared("vehicle"); check("Màu bị ẩn, không bị xóa", d["mau"]["active"] is False and d["den_phanh"]["active"] is True); check("Nhãn cũ còn nguyên giá trị", labels(m, A)["m17"]["data"]["attributes"] == {"mau": "Đỏ"})
snap = []
for w, l in ((t, L), (m, K), (c, C)):
    assert step(w, "submit", A, lease_id=l)[0] == 200; step(w, "approve", R1); snap.append(step(w, "approve", R2)[1]["data"]["snapshot"]["snapshot_id"])
r = expect("Xuất gói", call("POST", f"/vam/v1/projects/{pid}/exports", {"snapshot_ids": snap, "format": "vam"}, M), 202, "OK")
z = call("GET", f"/vam/v1/jobs/{r['job_id']}/file", tok=M, plain=True)[1]; F = zipfile.ZipFile(io.BytesIO(z)); mf = json.loads(F.read("manifest.json")); rows = {x["id"]: x["data"] for x in map(json.loads, F.read("labels.jsonl").decode().splitlines())}
check("Gói ghi khai báo thuộc tính", {a["key"] for x in mf["classes"] if x["key"] == "vehicle" for a in x["attributes"]} == {"mau", "den_phanh", "so_cho", "bien_so", "huong", "toc_do"}); check("Gói ghi giá trị, thứ tự, nhóm", rows["m17"]["z"] == 4 and rows["b17"]["group"] == 3 and rows["b17"]["keyframes"][0]["attributes"] == {"den_phanh": True})
N, _ = new_project(M, "thuoc-tinh-nhap", sys.argv[4], ("vehicle", "pedestrian")); r = expect("Nhập vào dự án chưa khai báo", call("POST", f"/vam/v1/projects/{N}/imports?confirm=true", raw=z, head={"Content-Type": "application/zip"}, tok=M), 202, "OK")
check("Khai báo được mang theo", {k: v | {"active": 1} for k, v in declared("vehicle", N).items()} == {k: v | {"active": 1} for k, v in declared("vehicle").items()})
ids = {x["kind"]: x["task_id"] for x in r["report"]["tasks"]}; check("Nhãn ở dự án mới giống hệt nguồn", all(labels(ids[k], M) == labels(w, M) for k, w in (("box2d", t), ("mask2d", m), ("box3d", c))))
O, _ = new_project(M, "thuoc-tinh-lech", sys.argv[4], ("vehicle", "pedestrian")); put("vehicle", [MAU | {"type": "radio"}], p=O); expect("Dự án có cùng mã khác loại thì từ chối", call("POST", f"/vam/v1/projects/{O}/imports?confirm=true", raw=z, head={"Content-Type": "application/zip"}, tok=M), 409, "INVALID_STATE")
finish()
