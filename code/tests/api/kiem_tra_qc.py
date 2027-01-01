"""QC lúc nộp bài: còn cảnh báo hoặc khung chưa kiểm được thì phải ghi lý do, lý do nằm trong lịch sử việc.

Chạy: python kiem_tra_qc.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu>
"""
import sys, uuid
from concurrent.futures import ThreadPoolExecutor

from chung import P, call, check, expect, finish, good, kf, lock, login, new, new_project, new_task, patch, rev, st, step

WHO = ("quanly", "gan", "duyet1", "duyet2", "ngoai")
with ThreadPoolExecutor(5) as ex: T = dict(zip(WHO, ex.map(login, WHO)))
M, A, R1, R2, N = (T[k] for k in WHO); team = [P[k]["id"] for k in WHO[1:4]]
pid, seq = new_project(M, "QC luc nop", sys.argv[4])
for who, role in (("gan", "annotator"), ("duyet1", "review1"), ("duyet2", "review2")): good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": P[who]["id"], "role": role, "active": True}, M)
events = lambda t: good("GET", f"/vam/v1/tasks/{t}/events", tok=M)
state = lambda t: good("GET", f"/vam/v1/tasks/{t}", tok=M)["state"]
qc = lambda t, tok=A: good("GET", f"/vam/v1/tasks/{t}/qc", tok=tok)
cube = lambda f, x: {"frame": f, "center": [x, 2.5, 0.75], "rotation": [1, 0, 0, 0], "occluded": False, "outside": False}
solid = lambda i, track, kfs: new(i, track, kfs, kind="box3d", data={"space": "ego", "size": [4.4, 1.8, 1.5], "excluded_frames": [], "keyframes": kfs})


def draw(kind, ops):
    """Việc mới của người gán, đã lưu nhãn và còn giữ khóa."""
    t = new_task(seq, kind, M, team); lease = lock(t, A, "qc")[1]["data"]["lease_id"]
    if ops: r = patch(t, A, lease, ops); assert r[0] == 200, r
    return t, lease


def submit(t, lease, reason, op=None, v=None):
    """Khác step(): thiếu lý do thì gửi đúng như vậy, không tự điền."""
    body = {"task_rev": v or rev(t), "client_op": op or str(uuid.uuid4()), "lease_id": lease} | ({} if reason is None else {"reason": reason})
    return call("POST", f"/vam/v1/tasks/{t}/submit", body, A)


def refused(name, t, lease, warnings, unchecked):
    """Thiếu lý do hay lý do trống đều bị từ chối và không để lại gì."""
    before = (rev(t), state(t), len(events(t)))
    for what, reason in (("không ghi lý do", None), ("lý do trống", ""), ("lý do chỉ có khoảng trắng", "   ")):
        r = submit(t, lease, reason); expect(f"{name}, {what}: từ chối nộp", r, 409, "INVALID_STATE")
        check(f"{name}, {what}: báo đúng số cảnh báo và số khung chưa kiểm", f"has {warnings} warnings and could not check {unchecked} frames" in (r[1].get("message") or ""), r[1].get("message"))
    check(f"{name}: trạng thái, phiên bản và lịch sử giữ nguyên", (rev(t), state(t), len(events(t))) == before, before)


print("-- Hộp 2D trùng chỗ")
two = [new("a1", "xe-1", [kf(40), kf(42)]), new("a2", "xe-2", [kf(40), kf(42, 400)])]
t, L = draw("box2d", two); before = (rev(t), len(events(t))); q = qc(t)
check("QC thấy đúng một cảnh báo hai hộp cùng chỗ", [(x["code"], x["frame"], {x["label_id"], x["other_label_id"]}) for x in q["findings"]] == [("same_place", 40, {"a1", "a2"})] and q["unchecked_frames"] == [], q)
check("QC trả phiên bản đã kiểm và không ghi gì", q["task_rev"] == before[0] and (rev(t), len(events(t))) == before, q["task_rev"])
expect("Người ngoài dự án không xem được QC", call("GET", f"/vam/v1/tasks/{t}/qc", tok=N), 403)
refused("Còn cảnh báo", t, L, 1, 0)
expect("Bị từ chối nộp rồi vẫn giữ khóa và lưu tiếp được", patch(t, A, L, [new("a3", "xe-3", [kf(43, 250)])]), 200, "OK")

print("-- Có lý do")
why = "Hai xe đỗ sát nhau, đã xem lại"; op = str(uuid.uuid4()); v = rev(t); n = len(events(t))
r = submit(t, L, why, op, v); expect("Ghi lý do thì nộp được", r, 200, "OK"); check("Việc sang vòng 1", state(t) == "review1")
last = events(t)[-1]; check("Lịch sử giữ đúng lý do và người nộp", (last["action"], last["reason"], last["actor"]) == ("submit", why, P["gan"]["id"]), last)
check("Người duyệt 1 đọc được lý do", good("GET", f"/vam/v1/tasks/{t}/events", tok=R1)[-1]["reason"] == why)
r2 = submit(t, L, why, op, v); check("Gửi lại cùng yêu cầu trả kết quả cũ, không thêm sự kiện", r2[0] == 200 and r2[1]["data"] == r[1]["data"] and len(events(t)) == n + 1, r2[0])
check("Người duyệt 1 vẫn thấy cảnh báo", len(qc(t, R1)["findings"]) == 1)

print("-- Bị trả về rồi nộp lại")
i = good("POST", f"/vam/v1/tasks/{t}/issues", {"task_rev": rev(t), "client_op": str(uuid.uuid4()), "frame": 40, "position": {"x": 10, "y": 20}, "body": "Xem lại hai xe"}, R1)["issue"]["issue_id"]
expect("Người duyệt 1 trả về", step(t, "return", R1, reason="xem lại"), 200, "OK"); L = lock(t, A, "qc")[1]["data"]["lease_id"]
expect("Trả lời góp ý", call("POST", f"/vam/v1/issues/{i}/answer", {"task_rev": rev(t), "client_op": str(uuid.uuid4()), "body": "đã xem", "lease_id": L}, A), 200, "OK")
refused("Lý do lần trước không dùng lại cho lần sau", t, L, 1, 0)
w = {x["id"]: x["rev"] for x in good("GET", f"/vam/v1/tasks/{t}/annotations", tok=A)["labels"]}
expect("Sửa hộp trùng ra chỗ khác", patch(t, A, L, [{"op": "update", "id": "a2", "base_rev": w["a2"], "data": {"keyframes": [kf(40, 400)]}}]), 200, "OK")
check("Sửa xong thì hết cảnh báo", qc(t)["findings"] == []); expect("Hết cảnh báo thì nộp được không cần lý do", submit(t, L, None), 200, "OK")

print("-- Không có cảnh báo")
t, L = draw("box2d", [new("b1", "xe-1", [kf(40), kf(42)]), new("b2", "xe-2", [kf(40, 400), kf(42, 400)])])
check("QC không báo gì", qc(t)["findings"] == [] and qc(t)["unchecked_frames"] == []); expect("Nộp được khi không ghi lý do", submit(t, L, None), 200, "OK"); check("Việc sang vòng 1", state(t) == "review1")
t, L = draw("mask2d", []); expect("Mặt nạ chưa có QC nên không đòi lý do", submit(t, L, None), 200, "OK")

print("-- Hộp 3D, đoạn này thiếu tư thế xe")
t, L = draw("box3d", [solid("c1", "xe-1", [cube(40, 10), cube(42, 12)])]); q = qc(t)
check("Khung không so được chuyển động được liệt kê", q["findings"] == [] and q["unchecked_frames"] == [40, 42], q); refused("Có khung chưa kiểm được", t, L, 0, 2)
expect("Ghi lý do thì nộp được", submit(t, L, "Đoạn này không có tư thế xe"), 200, "OK"); check("Lý do nằm trong lịch sử", events(t)[-1]["reason"] == "Đoạn này không có tư thế xe")
t, L = draw("box3d", [solid("d1", "xe-1", [cube(40, 10)])]); expect("Hộp 3D chỉ có một khung thì không có gì để so, không đòi lý do", submit(t, L, None), 200, "OK")
finish()
