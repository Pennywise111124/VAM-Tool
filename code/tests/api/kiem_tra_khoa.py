"""K08: khóa sửa theo nhiệm vụ. Dùng dự án A do kiem_tra_du_an.py tạo.

Chạy: python kiem_tra_khoa.py <địa chỉ> <container MySQL> <tệp trạng thái của K07>
"""
import json, time
from concurrent.futures import ThreadPoolExecutor

from chung import P, call, check, clear, detail, expect, expire, finish, free, left, lock, login, sql, st, t12, t13

snap = lambda: sql(f"SELECT id,state,rev FROM vam_task WHERE id IN ({t12},{t13}); SELECT COUNT(*) FROM vam_event; SELECT COUNT(*) FROM vam_operation; SELECT COUNT(*) FROM data_edit WHERE data_id>=804;")

clear(); before = snap(); A, B, R, M = login("gan"), login("gan"), login("duyet1"), login("quanly")
print("-- Cấp khóa")
r = expect("Người gán nhận khóa", lock(t12, A, "tab-a"), 200, "OK"); L = r["lease_id"]
check("Khóa kéo dài 90 giây", 85 < left(r["expires_at"]) <= 91, f"{left(r['expires_at']):.1f} giây")
d = detail(t12, R); check("Người duyệt thấy ai đang sửa, không thấy mã khóa", d["lease_owner"] == P["gan"]["id"] and d["lease_owner_name"] and L not in json.dumps(d), d["lease_owner_name"])
expect("Người duyệt không được cấp khóa", lock(t12, R, "tab-r"), 403, "FORBIDDEN"); expect("Quản lý không được cấp khóa", lock(t12, M, "tab-m"), 403, "FORBIDDEN")
expect("Người ngoài không được cấp khóa", lock(t12, login("ngoai"), "tab-x"), 403, "FORBIDDEN"); check("Chưa đăng nhập bị từ chối", lock(t12, None, "tab")[0] == 401)
e = expect("Tab khác cùng phiên phải đợi", lock(t12, A, "tab-b"), 423, "LEASE_INVALID"); check("Lỗi 423 nêu người giữ và giờ hết hạn", e["lease_owner"] == P["gan"]["id"] and e["lease_expires_at"])
expect("Phiên khác khai cùng tab_id vẫn phải đợi", lock(t12, B, "tab-a"), 423, "LEASE_INVALID")
r13 = expect("Việc 13 trên cùng dataId có khóa riêng", lock(t13, B, "tab-b"), 200, "OK")
expect("Thiếu tab_id bị từ chối", call("POST", f"/vam/v1/tasks/{t12}/lock", {}, A), 400, "PARAM_ERROR")

print("-- Gia hạn")
sql(f"UPDATE vam_task SET lease_until = UTC_TIMESTAMP(6) + INTERVAL 20 SECOND WHERE id={t12};")
r = expect("Gia hạn đúng mã", lock(t12, A, "tab-a", L), 200, "OK"); check("Gia hạn giữ mã và đủ lại 90 giây", r["lease_id"] == L and left(r["expires_at"]) > 85)
for n, a in (("mã bịa", (A, "tab-a", "x")), ("đúng mã, khác phiên", (B, "tab-a", L)), ("đúng mã, khác tab", (A, "tab-b", L)), ("mã của việc khác", (B, "tab-b", r13["lease_id"]))): expect(f"Gia hạn bằng {n} bị từ chối", lock(t12, *a), 423, "LEASE_INVALID")
r2 = expect("Cùng tab tải lại trang nhận mã mới", lock(t12, A, "tab-a"), 200, "OK"); expect("Mã trước khi tải lại hết tác dụng", lock(t12, A, "tab-a", L), 423, "LEASE_INVALID"); L = r2["lease_id"]

print("-- Nhả và hết hạn")
expect("Nhả bằng mã sai bị từ chối", free(t12, A, "tab-a", "x"), 423, "LEASE_INVALID"); expect("Phiên khác không nhả được", free(t12, B, "tab-a", L), 423, "LEASE_INVALID")
check("Khóa còn nguyên sau hai lần nhả sai", detail(t12, A)["lease_owner"] == P["gan"]["id"])
expect("Nhả đúng mã", free(t12, A, "tab-a", L), 204); expect("Gửi lặp lệnh nhả", free(t12, A, "tab-a", L), 204); check("Không còn người sửa", detail(t12, A)["lease_owner"] is None)
L1 = lock(t12, A, "tab-a")[1]["data"]["lease_id"]; expire(t12)
expect("Hết hạn thì không gia hạn được, dù chưa ai lấy", lock(t12, A, "tab-a", L1), 423, "LEASE_INVALID")
L2 = expect("Phiên khác nhận khóa sau khi hết hạn", lock(t12, B, "tab-b"), 200, "OK")["lease_id"]
expect("Mã cũ L1 không nhả được khóa L2", free(t12, A, "tab-a", L1), 423, "LEASE_INVALID"); expect("L2 vẫn gia hạn được", lock(t12, B, "tab-b", L2), 200, "OK")

print("-- Tranh khóa cùng lúc")
wins = []
for i in range(20):
    clear()
    with ThreadPoolExecutor(8) as ex: rs = list(ex.map(lambda k: lock(t12, (A, B)[k % 2], f"tab-{k}"), range(8)))
    wins.append((sum(x[0] == 200 for x in rs), sum(x[0] == 423 for x in rs)))
check("20 lượt, 8 tab cùng xin, mỗi lượt đúng một tab được", wins == [(1, 7)] * 20)

print("-- Thu khóa")
clear(); lock(t12, B, "tab-b"); lock(t13, B, "tab-b"); call("GET", "/user/logout", tok=B)
check("Đăng xuất ở đường gốc nhả mọi khóa của phiên", sql(f"SELECT COUNT(*) FROM vam_task WHERE id IN ({t12},{t13}) AND lease_id IS NOT NULL;") == "0")
C = login("gan"); lock(t12, C, "tab-c"); lock(t13, A, "tab-a"); call("POST", "/vam/v1/auth/logout", tok=C)
check("Đăng xuất qua VAM chỉ nhả khóa của phiên đó", detail(t12, A)["lease_owner"] is None and detail(t13, A)["lease_owner"] == P["gan"]["id"])
L = lock(t12, A, "tab-a")[1]["data"]["lease_id"]; mem = lambda on: call("POST", f"/vam/v1/projects/{st['project_a']}/members", {"user_id": P["gan"]["id"], "role": "annotator", "active": on}, M)
mem(False); expect("Mất vai thì không gia hạn được", lock(t12, A, "tab-a", L), 403, "FORBIDDEN"); check("Khóa được thu khi mất vai", sql(f"SELECT COUNT(*) FROM vam_task WHERE id={t12} AND lease_id IS NOT NULL;") == "0"); mem(True)
for s, h, c in (("review1", 409, "INVALID_STATE"), ("accepted", 423, "TASK_ACCEPTED"), ("rework", 200, "OK")): sql(f"UPDATE vam_task SET state='{s}' WHERE id={t12};"); expect(f"Xin khóa khi việc ở {s}", lock(t12, A, "tab-a"), h, c)
sql(f"UPDATE vam_task SET state='annotating' WHERE id={t12};")

print("-- Đồng hồ thật")
clear(); r = lock(t12, A, "tab-a")[1]["data"]; D = login("gan"); t0 = time.time(); time.sleep(30)
expect("Giây 30, gia hạn", lock(t12, A, "tab-a", r["lease_id"]), 200, "OK"); time.sleep(max(0, 95 - (time.time() - t0)))
expect("Giây 95, vẫn còn khóa nhờ gia hạn", lock(t12, D, "tab-d"), 423, "LEASE_INVALID"); time.sleep(max(0, 121 - (time.time() - t0)))
expect("Giây 121, hết hạn nên tab khác nhận được", lock(t12, D, "tab-d"), 200, "OK")
clear(); check("Không đổi phiên bản, sự kiện hay khóa data_edit", snap() == before)
finish()
