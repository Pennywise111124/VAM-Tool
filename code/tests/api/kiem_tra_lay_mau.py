"""Lấy mẫu vòng duyệt 2, TC-22: 20 việc, đúng 10 việc vào vòng 2, 10 việc còn lại nghiệm thu sau vòng 1, dự án thường không đổi.

Chạy: python kiem_tra_lay_mau.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu>
"""
import subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

from chung import DB, P, call, check, expect, finish, good, lock, login, new_project, new_task, rev, st, step

WHO = ("lead", "quanly", "gan", "duyet1", "duyet2")
with ThreadPoolExecutor(5) as ex: T = dict(zip(WHO, ex.map(login, WHO)))
B, M, A, R1, R2 = (T[k] for k in WHO); team = [P[k]["id"] for k in WHO[2:]]
pid, seq = new_project(M, "Lay mau", sys.argv[4])
for who, role in (("gan", "annotator"), ("duyet1", "review1"), ("duyet2", "review2")): good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": P[who]["id"], "role": role, "active": True}, M)
S = f"/vam/v1/projects/{pid}/samples"
draw = lambda tasks, tok=B, percent=50, reason="thử TC-22": call("POST", S, {"percent": percent, "task_ids": tasks, "reason": reason}, tok)
events = lambda t: good("GET", f"/vam/v1/tasks/{t}/events", tok=M)
state = lambda r: r[1].get("data", {}).get("state")


def first(t):
    """Người gán nộp, người duyệt 1 chuyển tiếp."""
    lease = lock(t, A, "mau")[1]["data"]["lease_id"]; r = step(t, "submit", A, lease_id=lease); assert r[0] == 200, r
    return step(t, "approve", R1)


tasks = [new_task(seq, "box2d", M, team) for _ in range(20)]; other = new_task(seq, "box2d", M, team)

# Quyền và dữ liệu vào
expect("Lead chưa là quản lý dự án thì không bốc được", draw(tasks), 403)
good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": good("GET", "/user/logged", tok=B)["id"], "role": "manager", "active": True}, M)
expect("Quản lý không phải Lead thì không bốc được", draw(tasks, M), 403)
expect("Người gán không xem được danh sách bốc", call("GET", S, tok=A), 403)
for n, bad in (("0%", {"percent": 0}), ("100%", {"percent": 100}), ("lý do trống", {"reason": " "})): check(f"Từ chối {n}", draw(tasks, **bad)[0] in (400, 422))
check("Từ chối danh sách việc rỗng", draw([])[0] in (400, 422))
expect("Không bốc việc của dự án khác", draw([tasks[0], st["tasks"]["box2d"]]), 409, "INVALID_STATE")
check("Các lần bị từ chối không để lại gì", good("GET", S, tok=M) == [])

# Bốc 10 trong 20
r = draw(tasks); expect("Bốc 50% của 20 việc", r, 201); one = r[1]["data"]
picked = {t["task_id"] for t in one["tasks"] if t["picked"] is True}; rest = [t for t in tasks if t not in picked]
check("Đúng 10 việc vào vòng 2, đủ 20 việc trong danh sách", (len(picked), sorted(t["task_id"] for t in one["tasks"])) == (10, sorted(tasks)), len(picked))
expect("Không bốc lại được việc đã bốc", draw(tasks[:3]), 409, "INVALID_STATE")
done = {t: state(first(t)) for t in tasks if t != rest[-1]}
check("10 việc được bốc sang vòng 2", all(done[t] == "review2" for t in picked)); check("Việc không được bốc nghiệm thu ngay", all(done[t] == "accepted" for t in rest[:-1]))
e = events(rest[0])[-1]; check("Lịch sử ghi nghiệm thu không qua vòng 2, có lần bốc và lý do", e["action"] == "accept" and f"draw {one['sample_id']} sent 10 of 20" in (e["reason"] or "") and "thử TC-22" in e["reason"], e)
check("Có bản nghiệm thu cố định", len(good("GET", f"/vam/v1/tasks/{rest[0]}/snapshots", tok=M)) == 1)
p = next(iter(picked)); check("Việc được bốc nghiệm thu ở vòng 2", state(step(p, "approve", R2)) == "accepted")
now = good("GET", S, tok=M); check("Danh sách bốc không đổi sau khi duyệt", {t["task_id"] for t in now[0]["tasks"] if t["picked"]} == picked)

# Mở lại, dừng, dự án thường
step(rest[0], "reopen", M, reason="sửa lại"); check("Việc mở lại phải qua đủ hai vòng", state(first(rest[0])) == "review2")
expect("Quản lý không phải Lead thì không dừng được", call("POST", f"{S}/{one['sample_id']}/stop", {}, M), 403)
a = expect("Lead dừng lần bốc", call("POST", f"{S}/{one['sample_id']}/stop", {}, B), 200); check("Ghi người và lúc dừng", a["stopped_by"] and a["stopped_at"])
expect("Dừng rồi cũng không bốc lại được", draw([rest[-1]]), 409, "INVALID_STATE")
check("Sau khi dừng, việc chưa bốc trúng qua đủ hai vòng", state(first(rest[-1])) == "review2")
check("Việc không nằm trong lần bốc vẫn qua hai vòng", state(first(other)) == "review2")
expect("Việc đã tới vòng 2 thì không bốc được", draw([other]), 409, "INVALID_STATE")
check("Việc đó nghiệm thu ở vòng 2", state(step(other, "approve", R2)) == "accepted")
t = new_task(st["sequence"], "box2d", M, team); check("Dự án khác vẫn duyệt đủ hai vòng", state(first(t)) == "review2")

# Dừng lần bốc đúng lúc người duyệt 1 bấm duyệt
def ready():
    """Bốc 1 trong 2 việc rồi nộp việc không trúng. Trả về lần bốc và việc đang chờ người duyệt 1."""
    d = good("POST", S, {"percent": 50, "task_ids": [new_task(seq, "box2d", M, team) for _ in range(2)], "reason": "thử tranh nhau"}, B)
    t = next(x["task_id"] for x in d["tasks"] if not x["picked"]); lease = lock(t, A, "mau")[1]["data"]["lease_id"]
    r = step(t, "submit", A, lease_id=lease); assert r[0] == 200, r
    return d["sample_id"], t


# Giữ lệnh dừng dở dang 4 giây, để lượt duyệt chắc chắn rơi vào giữa. Máy chủ phải chờ lệnh dừng xong rồi mới quyết định.
d, t = ready()
with subprocess.Popen(["docker", "exec", "-i", DB, "sh", "-c", 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -N -n xtreme1'], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as held:
    held.stdin.write(f"START TRANSACTION; UPDATE vam_sample SET stopped_by={P['lead']['id']}, stopped_at=UTC_TIMESTAMP(6) WHERE id={d}; SELECT 'da-giu'; DO SLEEP(4); COMMIT;\n".encode()); held.stdin.close()
    check("Lệnh dừng đang giữ lần bốc", held.stdout.readline().strip() == b"da-giu")
    start = time.monotonic(); r = step(t, "approve", R1); took = time.monotonic() - start
check("Lượt duyệt chờ lệnh dừng xong", r[0] == 200 and took > 1, f"HTTP {r[0]}, {took:.1f} giây"); check("Dừng trước thì việc phải sang vòng 2", state(r) == "review2", state(r))

# Hai lệnh gửi cùng lúc nhiều lần: không lỗi máy chủ, không khóa chết, kết quả trả về khớp với lịch sử và lần bốc
seen = {"accepted": 0, "review2": 0}; wrong = []
for i in range(20):
    d, t = ready(); v = rev(t); gate = threading.Barrier(2)

    def go(late, act):
        gate.wait(15); time.sleep(late); return act()

    with ThreadPoolExecutor(2) as ex:
        x = ex.submit(go, max(0, i % 5 - 2) * 0.01, lambda: step(t, "approve", R1, v=v)); y = ex.submit(go, max(0, 2 - i % 5) * 0.01, lambda: call("POST", f"{S}/{d}/stop", {}, B)); r, q = x.result(), y.result()
    now = state(r); last = events(t)[-1]
    if r[0] != 200 or q[0] != 200 or not q[1]["data"]["stopped_at"] or now not in seen or last["new_state"] != now or (now == "accepted") != (f"draw {d} sent" in (last["reason"] or "")): wrong.append((i, r[0], q[0], now))
    else: seen[now] += 1
check("20 lượt dừng và duyệt cùng lúc đều nhất quán", not wrong, wrong or seen)
finish()
