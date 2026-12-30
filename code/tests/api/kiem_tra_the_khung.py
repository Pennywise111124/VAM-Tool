"""Thẻ khung: danh sách thẻ riêng của dự án, thuộc tính riêng, lưu nhãn, xuất và nhập gói.

Chạy: python kiem_tra_the_khung.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu>
"""
import io, json, sys, zipfile

from chung import P, call, check, expect, finish, labels, lock, login, new, new_project, new_task, patch, rev, step

M, A, R1, R2 = (login(k) for k in ("quanly", "gan", "duyet1", "duyet2")); team = [P[k]["id"] for k in ("gan", "duyet1", "duyet2")]
C, seq = new_project(M, "Dự án có thẻ", sys.argv[4]); path = f"/vam/v1/projects/{C}"
for u, r in zip(team, ("annotator", "review1", "review2")): call("POST", path + "/members", {"user_id": u, "role": r, "active": True}, M)
put = lambda tags, who=M: call("PUT", path + "/tags", {"tags": tags}, who)
scene, bad = {"key": "tag_scene", "name": "Scene"}, {"key": "tag_problem", "name": "Image problem"}
weather = {"key": "weather", "name": "Weather", "type": "select", "mutable": False, "options": ["Clear", "Rain"]}
night = {"key": "night", "name": "Night", "type": "checkbox", "mutable": True}

print("-- Khai báo")
got = expect("Dự án mới chưa có thẻ", call("GET", path + "/classes", tok=M), 200, "OK"); check("Danh sách thẻ rỗng", got["tags"] == []); classes = got["classes"]
expect("Người gán không khai báo được thẻ", put([scene], A), 403)
got = expect("Khai báo hai thẻ", put([scene, bad]), 200, "OK"); check("Đủ hai thẻ, đúng thứ tự", [(e["key"], e["name"], e["active"]) for e in got["tags"]] == [("tag_scene", "Scene", True), ("tag_problem", "Image problem", True)])
for n, tags in {"trùng khóa lớp vật thể": [{"key": "vehicle", "name": "Vehicle"}], "khóa có dấu cách": [{"key": "a b", "name": "A"}], "tên trống": [{"key": "tag_a", "name": " "}],
                "trùng tên": [scene, {"key": "tag_b", "name": "scene"}], "trùng khóa": [scene, scene | {"name": "Other"}], "không phải danh sách": None}.items():
    expect(f"Từ chối {n}", put(tags), 400)
check("Lần sai không đổi danh sách", len([e for e in call("GET", path + "/classes", tok=M)[1]["data"]["tags"] if e["active"]]) == 2)
expect("Thuộc tính của thẻ", call("PUT", path + "/classes/tag_scene/attributes", {"attributes": [weather, night]}, M), 200, "OK")
expect("Thuộc tính của lớp không có", call("PUT", path + "/classes/tag_none/attributes", {"attributes": [weather]}, M), 400)
got = call("GET", path + "/classes", tok=A)[1]["data"]; check("Thẻ có hai thuộc tính, lớp vật thể không đổi", [a["key"] for a in got["tags"][0]["attributes"]] == ["weather", "night"] and got["classes"] == classes)
old = [{k: e[k] for k in ("key", "name", "active")} for e in got["tags"]]; since = lambda b, tags: call("PUT", path + "/tags", {"tags": tags, "base": b}, M)
expect("Lưu từ danh sách đang có", since(old, old), 200, "OK"); expect("Danh sách đọc trước khi người khác đổi thì bị từ chối", since(old[:1], old[:1]), 409, "INVALID_STATE")
check("Đủ hai thẻ sau lần bị từ chối", len([e for e in call("GET", path + "/classes", tok=M)[1]["data"]["tags"] if e["active"]]) == 2)

print("-- Gán nhãn")
t = new_task(seq, "box2d", M, team); L = lock(t, A, "tab")[1]["data"]["lease_id"]
tag = lambda i, key, frame, fixed=None, values=None, **k: (lambda c: c["data"].update({"attributes": fixed} if fixed else {}) or c)(new(i, None, [{"frame": frame, "occluded": False, "outside": False} | ({"attributes": values} if values else {})], kind="tag2d", **k) | {"class": key})
r = expect("Gắn thẻ ở hai khung", patch(t, A, L, [tag("a", "tag_scene", 40, {"weather": "Rain"}, {"night": True}), tag("b", "tag_scene", 41, {"weather": "Clear"}), tag("c", "tag_problem", 40)]), 200, "OK")
got = labels(t, A); check("Mỗi khung có thẻ và thuộc tính của nó", got["a"]["data"]["attributes"] == {"weather": "Rain"} and got["a"]["data"]["keyframes"][0]["attributes"] == {"night": True} and got["b"]["data"]["attributes"] == {"weather": "Clear"}, got["a"]["data"])
expect("Từ chối giá trị ngoài danh sách", patch(t, A, L, [tag("d", "tag_scene", 42, {"weather": "Snow"})]), 422, "INVALID_LABEL")
expect("Từ chối thuộc tính của lớp vật thể", patch(t, A, L, [tag("d", "tag_problem", 42, {"weather": "Rain"})]), 422, "INVALID_LABEL")
expect("Từ chối thẻ không có", patch(t, A, L, [tag("d", "tag_none", 42)]), 422, "INVALID_LABEL")
box = new("e", None, [{"frame": 42, "x": 10, "y": 10, "w": 50, "h": 40, "occluded": False, "outside": False}], kind="box2d") | {"class": "tag_scene"}
expect("Hộp không dùng được lớp của thẻ", patch(t, A, L, [box]), 422, "INVALID_LABEL")

print("-- Đổi tên và bỏ thẻ")
got = expect("Đổi tên Scene, bỏ thẻ kia", put([scene | {"name": "Whole scene"}]), 200, "OK"); check("Thẻ bỏ ra chỉ bị ẩn", [(e["name"], e["active"]) for e in got["tags"]] == [("Whole scene", True), ("Image problem", False)])
expect("Nhãn cũ của thẻ đã bỏ vẫn sửa được", patch(t, A, L, [{"op": "delete", "id": "b", "base_rev": 1, "scope": "track"}]), 200, "OK"); check("Còn hai nhãn", set(labels(t, A)) == {"a", "c"})

print("-- Nghiệm thu, xuất và nhập")
assert step(t, "submit", A, lease_id=L)[0] == 200
step(t, "approve", R1); snap = step(t, "approve", R2)[1]["data"]["snapshot"]["snapshot_id"]
r = expect("Xuất gói", call("POST", path + "/exports", {"snapshot_ids": [snap], "format": "vam"}, M), 202, "OK"); z = call("GET", f"/vam/v1/jobs/{r['job_id']}/file", tok=M, plain=True)[1]
listed = {e["key"]: e for e in json.loads(zipfile.ZipFile(io.BytesIO(z)).read("manifest.json"))["classes"]}; check("Gói ghi thẻ và thuộc tính", listed["tag_scene"]["kinds"] == "tag2d" and len(listed["tag_scene"]["attributes"]) == 2, listed.get("tag_scene"))
D, _ = new_project(M, "Dự án nhận thẻ", sys.argv[4]); r = expect("Nhập vào dự án chưa có thẻ", call("POST", f"/vam/v1/projects/{D}/imports?confirm=true", raw=z, head={"Content-Type": "application/zip"}, tok=M), 202, "OK")
n = r["report"]["tasks"][0]["task_id"]; check("Nhập không có cảnh báo", r["report"]["warnings"] == [], r["report"]["warnings"]); check("Nhãn ở dự án mới giống nguồn", labels(n, M) == labels(t, M))
got = call("GET", f"/vam/v1/projects/{D}/classes", tok=M)[1]["data"]["tags"]; check("Dự án mới có thẻ và thuộc tính", {e["key"] for e in got} == {"tag_scene", "tag_problem"} and [a["key"] for a in next(e for e in got if e["key"] == "tag_scene")["attributes"]] == ["weather", "night"], got)
finish()
