"""K10: đọc, lưu nhãn và mặt nạ qua API. Dùng dự án A do kiem_tra_du_an.py tạo, xóa nhãn thử của việc 12-14.

Chạy: python kiem_tra_luu_nhan.py <địa chỉ> <container MySQL> <tệp trạng thái của K07>
"""
import hashlib, io, uuid
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

from chung import call, check, clear, expect, expire, finish, free, lock, login, sql, t12, t13, t14

wipe = lambda: sql(f"""SET FOREIGN_KEY_CHECKS=0; DELETE e FROM vam_event_label e JOIN vam_label_ref l ON l.id=e.label_id WHERE l.task_id IN ({t12},{t13},{t14});
DELETE v FROM vam_label_version v JOIN vam_label_ref l ON l.id=v.label_id WHERE l.task_id IN ({t12},{t13},{t14}); DELETE m FROM vam_box_track_meta m JOIN vam_label_ref l ON l.id=m.label_id WHERE l.task_id IN ({t12},{t13},{t14});
DELETE FROM vam_label_ref WHERE task_id IN ({t12},{t13},{t14}); DELETE FROM vam_upload WHERE task_id IN ({t12},{t13},{t14}); DELETE FROM vam_operation WHERE task_id IN ({t12},{t13},{t14}) AND JSON_EXTRACT(result,'$.changed') IS NOT NULL; DELETE FROM vam_event WHERE task_id IN ({t12},{t13},{t14}) AND action='save_labels';""")
rev = lambda t: int(sql(f"SELECT rev FROM vam_task WHERE id={t};"))
saves = lambda t: int(sql(f"SELECT COUNT(*) FROM vam_event WHERE task_id={t} AND action='save_labels';"))
patch = lambda t, tok, lease, tr, ops, c=None: call("PATCH", f"/vam/v1/tasks/{t}/annotations", {"client_op": c or str(uuid.uuid4()), "lease_id": lease, "task_rev": tr, "ops": ops}, tok)
labels = lambda t, tok, f=None: {x["id"]: x for x in call("GET", f"/vam/v1/tasks/{t}/annotations" + (f"?frame={f}" if f is not None else ""), tok=tok)[1]["data"]["labels"]}
kf = lambda f, x=96, y=80, w=80, h=60, occ=False: {"frame": f, "x": x, "y": y, "w": w, "h": h, "occluded": occ, "outside": False}
new = lambda i, track, kfs, **k: {"op": "create", "base_rev": 0, "id": i, "kind": "box2d", "class": "vehicle", "track": track, "source": "manual", "data": {"camera": "FRONT", "excluded_frames": [], "keyframes": kfs}} | k
upd = lambda i, b, k: {"op": "update", "id": i, "base_rev": b, "data": {"keyframes": [k]}}
clear(); wipe(); edits = sql("SELECT COUNT(*) FROM data_edit;"); A, B, R, M = login("gan"), login("gan"), login("duyet1"), login("quanly"); L = lock(t12, A, "a")[1]["data"]["lease_id"]

print("-- Tạo và sửa một khung")
v = rev(t12); r = expect("Tạo a17 và a18 trong một gói", patch(t12, A, L, v, [new("a17", "xe-17", [kf(40), kf(42, 100), {"frame": 43, "occluded": False, "outside": True}]), new("a18", "xe-18", [kf(42, 300)])]), 200, "OK")
check("Cả gói chỉ tăng phiên bản nhiệm vụ một lần", rev(t12) == v + 1 == r["task_rev"]); a18 = labels(t12, A)["a18"]
body = [upd("a17", 1, kf(42, 100, 80, 90, 60, True))]; v = rev(t12); r1 = patch(t12, A, L, v, body, "op-812"); expect("Sửa a17 ở khung 42", r1, 200, "OK")
got = labels(t12, R); k = {x["frame"]: x for x in got["a17"]["data"]["keyframes"]}
check("Người duyệt ở phiên khác đọc lại đúng khung 42", k[42] == kf(42, 100, 80, 90, 60, True), k[42]); check("Khung 40 và 43 giữ nguyên", k[40] == kf(40) and k[43]["outside"] and len(k) == 3)
check("a18 không đổi nội dung và phiên bản", got["a18"] == a18); check("a17 lên rev 2, nhiệm vụ lên một bản", got["a17"]["rev"] == 2 and rev(t12) == v + 1)
f = {i: labels(t12, R, i)["a17"]["state"] for i in range(40, 44)}; check("Trạng thái từng khung ở chế độ gán tay", f == {40: "keyframe", 41: "unlabeled", 42: "keyframe", 43: "outside"}, f)

print("-- Gửi lặp")
n = saves(t12); r = patch(t12, A, L, v, body, "op-812"); check("Gửi lặp trả đúng kết quả cũ, không ghi thêm", r[0] == 200 and r[1]["data"] == r1[1]["data"] and rev(t12) == v + 1 and saves(t12) == n)
expect("Cùng client_op khác nội dung", patch(t12, A, L, v, [upd("a17", 1, kf(42, 1))], "op-812"), 409, "OP_REUSED")
v = rev(t12); n = saves(t12); body = [upd("a18", 1, kf(42, 310))]
with ThreadPoolExecutor(6) as ex: rs = list(ex.map(lambda _: patch(t12, A, L, v, body, "op-6"), range(6)))
check("6 yêu cầu trùng gửi cùng lúc chỉ ghi một lần", {x[0] for x in rs} == {200} and rev(t12) == v + 1 and saves(t12) == n + 1, [x[0] for x in rs])

print("-- Gói sai bị hủy toàn bộ")
v = rev(t12); full = labels(t12, A)
bad = {"một nhãn sai trong gói": [upd("a17", 2, kf(42, 5)), upd("a18", 2, kf(42, 5, w=0))], "ra ngoài ảnh 640×400": [upd("a17", 2, kf(42, 600))], "thiếu một cờ": [upd("a17", 2, {k: x for k, x in kf(42).items() if k != "outside"})],
       "hai cờ cùng đúng": [upd("a17", 2, kf(42, occ=True) | {"outside": True})], "khung ngoài nhiệm vụ": [upd("a17", 2, kf(44))], "lớp không có trong danh mục": [new("a19", "xe-19", [kf(42)], **{"class": "voi"})], "lớp sai loại nhãn": [new("a19", "xe-19", [kf(42)], **{"class": "lane"})],
       "sai loại nhãn": [new("a19", "xe-19", [kf(42)], kind="mask2d")], "nguồn giả": [new("a19", "xe-19", [kf(42)], source="model")], "camera không tồn tại": [new("a19", "xe-19", [kf(42)], data={"camera": "REAR", "keyframes": [kf(42)]})], "trùng vật trên cùng camera": [new("a19", "xe-17", [kf(42)])],
       "tạo lại mã đã có": [new("a17", "xe-20", [kf(42)])], "hai mốc trong một lệnh sửa": [{"op": "update", "id": "a17", "base_rev": 2, "data": {"keyframes": [kf(40), kf(42)]}}], "nhãn không tồn tại": [upd("zz", 1, kf(42))], "thiếu scope khi xóa": [{"op": "delete", "id": "a17", "base_rev": 2}],
       "trường lạ": [upd("a17", 2, kf(42) | {"goc": 5})], "tọa độ là chữ": [upd("a17", 2, kf(42) | {"x": "9"})], "xóa hộp cuối cùng bằng scope=frame": [{"op": "delete", "scope": "frame", "frame": 42, "id": "a18", "base_rev": 2}], "xóa ở khung trống": [{"op": "delete", "scope": "frame", "frame": 41, "id": "a17", "base_rev": 2}]}
for name, ops in bad.items():
    r = patch(t12, A, L, v, ops); check(f"422, {name}", r[0] == 422 and r[1]["code"] == "INVALID_LABEL" and r[1]["data"].get("label_id") and r[1]["data"].get("field") and r[1]["data"].get("request_id"), r[1].get("data", {}).get("field"))
check("Sau mọi gói sai, nhãn và phiên bản giữ nguyên", labels(t12, A) == full and rev(t12) == v); expect("Thiếu ops", patch(t12, A, L, v, []), 400, "PARAM_ERROR")

print("-- Quyền và khóa")
one = [upd("a17", 2, kf(42, 7))]
for who, tok in (("Người duyệt", R), ("Quản lý", M), ("Người ngoài", login("ngoai"))): expect(f"{who} không ghi được", patch(t12, tok, L, v, one), 403, "FORBIDDEN")
expect("Người ngoài không đọc được", call("GET", f"/vam/v1/tasks/{t12}/annotations", tok=login("ngoai")), 403, "FORBIDDEN"); expect("Cùng tài khoản, phiên khác", patch(t12, B, L, v, one), 423, "LEASE_INVALID"); expect("Không có khóa", patch(t12, A, None, v, one), 423, "LEASE_INVALID")
sql(f"UPDATE vam_task SET state='accepted' WHERE id={t12};"); expect("Việc đã nghiệm thu", patch(t12, A, L, v, one), 423, "TASK_ACCEPTED"); sql(f"UPDATE vam_task SET state='annotating' WHERE id={t12};"); check("Không lệnh nào ở trên ghi được", labels(t12, A) == full and rev(t12) == v)

print("-- TC-18A, 20 lượt")
ok = 0
for i in range(20):
    clear(); L1 = lock(t12, A, "a")[1]["data"]["lease_id"]; expire(t12); L2 = lock(t12, B, "b")[1]["data"]["lease_id"]; v, n, b = rev(t12), saves(t12), labels(t12, A); w = b["a17"]["rev"]
    x = patch(t12, A, L1, v, [upd("a17", w, kf(42, 200 + i))]); same = labels(t12, A) == b and rev(t12) == v and saves(t12) == n
    y = patch(t12, B, L2, v, [upd("a17", w, kf(42, 100 + i))]); ok += (x[0], x[1]["code"]) == (423, "LEASE_INVALID") and same and y[0] == 200 and rev(t12) == v + 1 and labels(t12, A)["a17"]["data"]["keyframes"][1]["x"] == 100 + i
check("Khóa cũ bị từ chối, khóa mới lưu được", ok == 20, f"{ok}/20")
expire(t12); expect("Hết hạn mà chưa ai lấy khóa vẫn phải xin lại", patch(t12, B, L2, rev(t12), [upd("a17", w + 1, kf(42))]), 423, "LEASE_INVALID")

print("-- TC-18B, 10 lượt lần lượt và 10 lượt cùng lúc")
clear(); L = lock(t12, A, "a")[1]["data"]["lease_id"]; ok = 0
for i in range(20):
    L = lock(t12, A, "a", L)[1]["data"]["lease_id"]; v, n = rev(t12), saves(t12); w = labels(t12, A)["a17"]["rev"]; req = [([upd("a17", w, kf(42, x))], str(uuid.uuid4())) for x in (10 + i, 200 + i)]
    with ThreadPoolExecutor(2 if i >= 10 else 1) as ex: rs = list(ex.map(lambda q: patch(t12, A, L, v, *q), req))
    good = [j for j in (0, 1) if rs[j][0] == 200]; j = good[0] if good else 0; now = labels(t12, A)["a17"]; again = patch(t12, A, L, v, *req[j])
    ok += len(good) == 1 and rs[1 - j][0] == 409 and rs[1 - j][1]["code"] == "STALE_REV" and rs[1 - j][1]["data"]["current_rev"] == v + 1 and now["rev"] == w + 1 and now["data"]["keyframes"][1]["x"] == (10 + i, 200 + i)[j] and rev(t12) == v + 1 and saves(t12) == n + 1 and again[1]["data"] == rs[j][1]["data"]
check("Đúng một yêu cầu thắng, yêu cầu kia nhận 409, gửi lại không ghi thêm", ok == 20, f"{ok}/20")
v = rev(t12); r = patch(t12, A, L, v, [upd("a17", 1, kf(42))]); check("base_rev cũ dù task_rev đúng", r[0] == 409 and r[1]["data"].get("label_id") == "a17", r[1]["code"])

print("-- Xóa một khung và cả track")
w = labels(t12, A)["a17"]["rev"]; r = expect("Xóa riêng khung 40", patch(t12, A, L, v, [{"op": "delete", "scope": "frame", "frame": 40, "id": "a17", "base_rev": w}]), 200, "OK")
check("Phản hồi nêu khung đã loại", r["changed"] == [{"id": "a17", "rev": w + 1, "excluded_frames": [40], "preserved_frames": []}], r["changed"]); check("Khung 40 bị loại, khung 42 còn hộp", (labels(t12, A, 40)["a17"]["state"], labels(t12, A, 42)["a17"]["state"]) == ("excluded", "keyframe"))
expect("Sửa thường vào khung đã xóa bị từ chối", patch(t12, A, L, v + 1, [upd("a17", w + 1, kf(40))]), 422, "INVALID_LABEL"); expect("Vẽ lại có xác nhận thì được", patch(t12, A, L, v + 1, [upd("a17", w + 1, kf(40)) | {"op": "restore_frame"}]), 200, "OK")
check("Danh sách loại đã rỗng và khớp bảng riêng", labels(t12, A)["a17"]["data"]["excluded_frames"] == [] and sql(f"SELECT COUNT(*) FROM vam_box_track_meta m JOIN vam_label_ref l ON l.id=m.label_id WHERE l.task_id={t12} AND m.rev<>l.rev;") == "0")
expect("Xóa cả track a18", patch(t12, A, L, v + 2, [{"op": "delete", "scope": "track", "id": "a18", "base_rev": 2}]), 200, "OK"); check("a18 biến mất, bản cũ còn trong lịch sử", "a18" not in labels(t12, A) and sql(f"SELECT COUNT(*) FROM vam_label_version v JOIN vam_label_ref l ON l.id=v.label_id WHERE l.task_id={t12} AND l.external_id='a18';") == "3")

print("-- Mặt nạ và TC-19")
def png(draw, size=(640, 400), mode="L"):
    m = Image.new(mode, size); [m.putpixel(p, 255 if mode == "L" else (255, 0, 0)) for p in draw]; o = io.BytesIO(); m.save(o, "PNG"); return o.getvalue()
pix = [(x, y) for x in range(100, 110) for y in range(80, 90) if not (104 <= x < 106 and 84 <= y < 86)]; good = png(pix); C = login("gan"); L13 = lock(t13, C, "c")[1]["data"]["lease_id"]
put = lambda b, lease=None, tok=None, typ="image/png": call("PUT", f"/vam/v1/tasks/{t13}/uploads/m17.png", tok=tok or C, raw=b, head={"Content-Type": typ, "X-VAM-Lease-Id": lease or L13})
mask = lambda up, i="m17", **k: {"op": "create", "base_rev": 0, "id": i, "kind": "mask2d", "frame": 42, "class": "vehicle", "track": "xe-17", "source": "manual", "data": {"camera": "FRONT", "width": 640, "height": 400, "upload_id": up} | k}
v13 = rev(t13); u = expect("Tải mặt nạ lên", put(good), 201, "OK"); check("Tải tệp chưa tăng phiên bản", rev(t13) == v13 and (u["width"], u["height"]) == (640, 400))
for name, b, typ in (("không phải PNG", b"abc", "image/png"), ("PNG cụt", good[:60], "image/png"), ("ảnh màu", png(pix, mode="RGB"), "image/png"), ("mặt nạ rỗng", png([]), "image/png"), ("sai Content-Type", good, "image/jpeg")): expect(f"Từ chối tệp {name}", put(b, typ=typ), 422, "INVALID_LABEL")
expect("Khóa sai không tải lên được", put(good, "x"), 423, "LEASE_INVALID"); small = put(png([(1, 1)], (10, 10)))[1]["data"]["upload_id"]; expect("Mặt nạ sai kích thước ảnh", patch(t13, C, L13, v13, [mask(small, width=10, height=10)]), 422, "INVALID_LABEL")
expect("Tệp tạm của người khác hoặc mã bịa", patch(t13, C, L13, v13, [mask("bia")]), 422, "INVALID_LABEL"); v = rev(t12); w = labels(t12, A)["a17"]["rev"]
with ThreadPoolExecutor(2) as ex: x, y = ex.submit(patch, t12, A, L, v, [upd("a17", w, kf(42, 100, 80, 80, 60, True))]), ex.submit(patch, t13, C, L13, v13, [mask(u["upload_id"])], "create-13"); x, y = x.result(), y.result()
check("Việc 12 và 13 trên cùng dataId lưu đồng thời", (x[0], y[0]) == (200, 200) and rev(t12) == v + 1 and rev(t13) == v13 + 1); check("Không tạo khóa data_edit gốc", sql("SELECT COUNT(*) FROM data_edit;") == edits)
s, b = call("GET", f"/vam/v1/tasks/{t13}/annotations/m17/mask", tok=R, plain=True); im = Image.open(io.BytesIO(b)); check("Đọc lại mặt nạ đúng từng byte, 96 pixel và lỗ 2×2", b == good and sum(1 for p in im.getdata() if p) == 96, hashlib.sha256(b).hexdigest()[:12])
r = patch(t13, C, L13, v13, [mask(u["upload_id"])], "create-13"); check("Gửi lặp sau khi tệp đã dùng vẫn trả kết quả cũ", r[0] == 200 and r[1]["data"] == y[1]["data"]); expect("Người ngoài không đọc được mặt nạ", call("GET", f"/vam/v1/tasks/{t13}/annotations/m17/mask", tok=login("ngoai")), 403, "FORBIDDEN")
expect("Không dùng lại tệp cho nhãn khác", patch(t13, C, L13, rev(t13), [mask(u["upload_id"], "m18") | {"track": "xe-18"}]), 422, "INVALID_LABEL")
up2 = lambda: put(png(pix[1:]))[1]["data"]["upload_id"]; old = up2(); sql(f"UPDATE vam_upload SET created_at=UTC_TIMESTAMP(6)-INTERVAL 25 HOUR WHERE id='{old}';"); expect("Tệp tải lên quá 24 giờ không gắn được vào nhãn", patch(t13, C, L13, rev(t13), [mask(old, "m19") | {"track": "xe-19"}]), 422, "INVALID_LABEL")
expect("Hai mặt nạ mới cho cùng một vật trong một gói", patch(t13, C, L13, rev(t13), [mask(up2(), "m20") | {"track": "xe-20"}, mask(up2(), "m21") | {"track": "xe-20"}]), 422, "INVALID_LABEL")
expect("Thay mặt nạ bằng xóa rồi tạo trong một gói", patch(t13, C, L13, rev(t13), [{"op": "delete", "scope": "object", "id": "m17", "base_rev": 1}, mask(up2(), "m17b")]), 200, "OK"); check("Chỉ còn mặt nạ mới", list(labels(t13, R)) == ["m17b"])

print("-- Hộp 3D nghiêng")
L14 = lock(t14, A, "a14")[1]["data"]["lease_id"]; q = [0.9, 0.3, 0.1, 0.3]; q = [round(c / sum(d * d for d in q) ** .5, 9) for c in q]
b3 = lambda rot, i="b17": {"op": "create", "base_rev": 0, "id": i, "kind": "box3d", "class": "vehicle", "track": "xe-17", "source": "manual", "data": {"space": "ego", "excluded_frames": [], "size": [4, 1.8, 1.6], "keyframes": [{"frame": 42, "center": [12, 1, 0.8], "rotation": rot, "occluded": True, "outside": False}]}}
expect("Quaternion không đơn vị bị từ chối", patch(t14, A, L14, rev(t14), [b3([1, 1, 0, 0])]), 422, "INVALID_LABEL"); expect("Lưu hộp nghiêng", patch(t14, A, L14, rev(t14), [b3(q)]), 200, "OK"); k = labels(t14, R)["b17"]["data"]["keyframes"][0]; check("Quaternion và hai cờ đọc lại nguyên vẹn", k["rotation"] == q and k["occluded"] is True and k["outside"] is False, k["rotation"])
free(t13, C, "c", L13); free(t14, A, "a14", L14); free(t12, A, "a", L); finish()
