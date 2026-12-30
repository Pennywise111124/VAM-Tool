"""Hủy và khôi phục việc, hạn làm, ưu tiên, ghi chú, tiến độ trong danh sách.

Chạy: python kiem_tra_ke_hoach.py <địa chỉ> <container MySQL> <tệp trạng thái của K07>
"""
import uuid
from concurrent.futures import ThreadPoolExecutor

from chung import P, call, check, expect, finish, good, kf, lock, login, new, new_task, patch, rev, st, step

WHO = ("quanly", "gan", "duyet1", "duyet2", "quanlyB", "ngoai")
with ThreadPoolExecutor(6) as ex: T = dict(zip(WHO, ex.map(login, WHO)))
M, A, R1 = T["quanly"], T["gan"], T["duyet1"]; team = [P[k]["id"] for k in ("gan", "duyet1", "duyet2")]; seq = st["sequence"]


def every(tok, mine):
    items, cursor = [], 0
    while cursor is not None:
        page = good("GET", f"/vam/v1/tasks?limit=100&cursor={cursor}" + ("&mine=1" if mine else ""), tok=tok); items += page["items"]; cursor = page["next_cursor"]
    return {i["task_id"]: i for i in items}


detail = lambda t, tok=M: good("GET", f"/vam/v1/tasks/{t}", tok=tok)
events = lambda t: good("GET", f"/vam/v1/tasks/{t}/events", tok=M)
plan = lambda t, tok=M, **k: call("POST", f"/vam/v1/tasks/{t}/plan", k, tok)

# Hạn, ưu tiên, ghi chú
body = {"sequence_id": seq, "kind": "box2d", "first_idx": 40, "last_idx": 43}
c = good("POST", "/vam/v1/tasks", body | {"due_on": "2027-01-31", "priority": "high", "note": "  Gán cả xe đỗ  "}, M)["task_id"]; d = detail(c)
check("Tạo việc kèm hạn, ưu tiên, ghi chú", (d["due_on"], d["priority"], d["note"]) == ("2027-01-31", "high", "Gán cả xe đỗ"), (d["due_on"], d["priority"], d["note"]))
check("Chi tiết có tên dự án và khóa nguồn", d["project_name"] and d["source_key"] == "s01")
expect("Ngày sai dạng", call("POST", "/vam/v1/tasks", body | {"due_on": "31/01/2027"}, M), 400); expect("Ngày không có thật", call("POST", "/vam/v1/tasks", body | {"due_on": "2027-02-31"}, M), 400)
expect("Ưu tiên lạ", call("POST", "/vam/v1/tasks", body | {"priority": "urgent"}, M), 400); expect("Ghi chú quá dài", plan(c, note="x" * 2001), 400)
t = new_task(seq, "box2d", M, team); d = detail(t); check("Việc tạo kiểu cũ: ưu tiên thường, không hạn", (d["due_on"], d["priority"], d["note"]) == (None, "normal", None))
L = lock(t, A, "tab")[1]["data"]["lease_id"]; v = rev(t)
expect("Quản lý đổi kế hoạch", plan(t, due_on="2027-02-01", priority="low", note="n"), 200); n = len(events(t))
check("Đổi kế hoạch không đổi phiên bản việc", rev(t) == v); expect("Người gán đang mở vẫn lưu được", patch(t, A, L, [new("a1", "xe-1", [kf(40), kf(42)])], v=v), 200)
plan(t, due_on="2027-02-01", priority="low", note="n"); check("Gửi lại y hệt không thêm dòng lịch sử", len([e for e in events(t) if e["action"] == "plan"]) == 1 and n)
expect("Người gán không đổi được kế hoạch", plan(t, A, priority="high"), 403, "FORBIDDEN"); expect("Quản lý dự án khác không đổi được", plan(t, T["quanlyB"], priority="high"), 403, "FORBIDDEN")
expect("Bỏ trống là xóa hạn", plan(t), 200); check("Hạn và ghi chú đã xóa", detail(t)["due_on"] is None and detail(t)["note"] is None)
plan(t, due_on="2027-02-01", priority="low", note="n"); expect("Chỉ gửi hạn", plan(t, due_on="2027-02-03", only=["due_on"]), 200); d = detail(t)
check("Ưu tiên và ghi chú giữ nguyên", (d["due_on"], d["priority"], d["note"]) == ("2027-02-03", "low", "n"), (d["due_on"], d["priority"], d["note"]))
plan(t, only=["note"]); d = detail(t); check("Chỉ xóa ghi chú, hạn và ưu tiên giữ nguyên", (d["due_on"], d["priority"], d["note"]) == ("2027-02-03", "low", None), (d["due_on"], d["priority"], d["note"]))
expect("Tên trường lạ", plan(t, only=["state"]), 400); plan(t)

# Tiến độ
mine = every(A, True); p = mine[t]["progress"]; check("Tiến độ: 2 khung có sửa, 1 vật, có giờ lưu", (p["edited_frames"], p["objects"]) == (2, 1) and p["saved_at"], p)
check("Chi tiết và danh sách cùng số", detail(t)["progress"] == p); check("Việc chưa làm: 0 khung", every(M, False)[c]["progress"] == {"edited_frames": 0, "objects": 0, "saved_at": None})

# Hủy và khôi phục
expect("Hủy phải có lý do", step(t, "cancel", M), 400); expect("Người gán không hủy được", step(t, "cancel", A, reason="x"), 403, "FORBIDDEN"); expect("Người ngoài không hủy được", step(t, "cancel", T["ngoai"], reason="x"), 403, "FORBIDDEN")
expect("Bản cũ thì không hủy", step(t, "cancel", M, v=1, reason="x"), 409, "STALE_REV"); expect("Chưa hủy thì không khôi phục", step(t, "restore", M, reason="x"), 409, "INVALID_STATE")
c1, v = str(uuid.uuid4()), rev(t); r = step(t, "cancel", M, c1, v, reason="tạo nhầm"); check("Hủy việc đang gán", r[0] == 200 and r[1]["data"]["state"] == "cancelled" and r[1]["data"]["assignee"] is None, r[1].get("data"))
check("Gửi lại yêu cầu hủy trả kết quả cũ", step(t, "cancel", M, c1, v, reason="tạo nhầm")[1]["data"] == r[1]["data"]); expect("Hủy lần nữa", step(t, "cancel", M, reason="x"), 409, "INVALID_STATE")
check("Người gán không còn thấy trong việc của mình", t not in every(A, True)); check("Quản lý vẫn thấy, trạng thái đã hủy", every(M, False)[t]["state"] == "cancelled")
expect("Đang mở mà việc bị hủy thì không lưu được", patch(t, A, L, [new("a2", "xe-2", [kf(41)])]), 409, "INVALID_STATE"); expect("Không xin khóa được", lock(t, A, "tab"), 409, "INVALID_STATE")
expect("Không nộp được", step(t, "submit", A, lease_id=L), 409, "INVALID_STATE"); expect("Không đổi người được", step(t, "assign", M, annotator=team[0], reviewer1=team[2], reviewer2=team[1], reason="x"), 409, "INVALID_STATE")
expect("Người duyệt không duyệt được", step(t, "approve", R1), 409, "INVALID_STATE")
r = step(t, "restore", M, reason="hủy nhầm"); check("Khôi phục về đúng bước, đúng người", r[0] == 200 and r[1]["data"]["state"] == "annotating" and r[1]["data"]["assignee"] == team[0], r[1].get("data"))
check("Nhãn còn nguyên sau khôi phục", [x["id"] for x in good("GET", f"/vam/v1/tasks/{t}/annotations", tok=A)["labels"]] == ["a1"])
L = lock(t, A, "tab")[1]["data"]["lease_id"]; expect("Làm tiếp được: nộp", step(t, "submit", A, lease_id=L), 200)
step(t, "cancel", M, reason="x"); r = step(t, "restore", M, reason="x"); check("Hủy khi chờ duyệt 1 rồi khôi phục", r[1]["data"]["state"] == "review1" and r[1]["data"]["assignee"] == team[1], r[1].get("data"))
r = step(c, "cancel", M, reason="x"); r2 = step(c, "restore", M, reason="x"); check("Việc chưa giao cũng hủy và khôi phục được", r[0] == 200 and r2[1]["data"]["state"] == "unassigned" and r2[1]["data"]["assignee"] is None, r2[1].get("data"))
check("Duyệt hết vòng sau khôi phục", step(t, "approve", R1)[0] == 200 and step(t, "approve", T["duyet2"])[1]["data"]["state"] == "accepted"); expect("Việc đã nghiệm thu không hủy được", step(t, "cancel", M, reason="x"), 409, "INVALID_STATE")
check("Lịch sử đủ hủy và khôi phục, có lý do", [(e["action"], e["reason"]) for e in events(t) if e["action"] in ("cancel", "restore")][:2] == [("cancel", "tạo nhầm"), ("restore", "hủy nhầm")])
step(c, "cancel", M, reason="dọn việc thử")
finish()
