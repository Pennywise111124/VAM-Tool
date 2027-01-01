"""Nhiều người cùng dùng. Chạy với <địa chỉ> <container MySQL> <tệp trạng thái> <thư mục đoạn mẫu> [số giây cùng lưu, mặc định 120]."""
import sys, time, uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier

from chung import P, call, check, expect, finish, free, good, kf, lock, login, new, new_project, new_task, patch, person, step


def require(ok, why):
    if not ok: raise RuntimeError(why)


def result(r, status=200, code="OK"):
    s, body = r
    require(s == status and (code is None or body.get("code") == code), f"HTTP {s} {body.get('code')} {body.get('message')}")
    return body.get("data")


def machine(who):
    tok = login(who)
    require(tok and tok not in tokens, f"{who} không có phiên mới")
    tokens.add(tok)
    return tok, uuid.uuid4().hex


def task(who, kind="box2d"):
    return new_task(seq, kind, M, [P[k]["id"] for k in (who, "d1", "d2")])


@contextmanager
def held(t, m, response=None):
    data = result(response if response is not None else lock(t, *m))
    lease = data["lease_id"]
    try:
        yield lease, data["task_rev"]
    finally:
        result(free(t, *m, lease), 204, None)


def read(t, tok):
    d = good("GET", f"/vam/v1/tasks/{t}/annotations", tok=tok)
    rows = {x["id"]: x for x in d["labels"]}
    require(d["task_id"] == t and len(rows) == len(d["labels"]), "Sai việc hoặc trùng mã nhãn")
    return d["task_rev"], rows


def matches(rows, *boxes):
    return (len(rows) == len(boxes) and all(b["id"] in rows and
            all(rows[b["id"]][k] == b[k] for k in ("kind", "class", "track", "source", "data")) for b in boxes))


def save(t, tok, lease, v, ops):
    d = result(patch(t, tok, lease, ops, v=v))
    require(d["task_id"] == t and d["task_rev"] == v + 1, f"Việc {t} lưu sai phiên bản")
    return d["task_rev"]


a17 = lambda x: new("a17", "xe-17", [kf(42, x)])
a18 = new("a18", "xe-18", [kf(42, 300)])
move = lambda i, b, k: {"op": "update", "id": i, "base_rev": b, "data": {"keyframes": [k]}}


def switch():
    t = task("g0")
    a, b = machine("g0"), machine("g0")
    with held(t, a) as (L, v):
        old = save(t, a[0], L, v, [a17(96), a18])
        r = lock(t, *b)
        if r[0] == 200:
            with held(t, b, r): raise RuntimeError("Máy 2 lấy được khóa khi máy 1 còn giữ")
        e = result(r, 423, "LEASE_INVALID")
        name = good("GET", f"/vam/v1/tasks/{t}", tok=b[0])["people"]["annotator"]["nickname"]
        check("Máy 2 thấy đúng người giữ", e["lease_owner"] == P["g0"]["id"] and bool(name.strip()) and e["lease_owner_name"] == name)
        w, rows = read(t, b[0])
        check("Máy 2 đọc đủ hai hộp", w == old and matches(rows, a17(96), a18))
        op = [move("a18", 1, kf(42, 320))]
        expect("Máy 2 không dùng được khóa của máy 1", patch(t, b[0], L, op, v=w), 423, "LEASE_INVALID")
        check("Bản bị từ chối không ghi đè", read(t, a[0]) == (old, rows))
        v = save(t, a[0], L, old, [move("a17", 1, kf(42, 200))])
    with held(t, b) as (L2, current):
        fresh, rows = read(t, b[0])
        check("Máy 2 nhận khóa mới, thấy a17 đã dịch và a18 còn nguyên",
              L2 != L and fresh == current == v and matches(rows, a17(200), a18))
        e = result(patch(t, b[0], L2, op, v=w), 409, "STALE_REV")
        check("Từ chối task_rev cũ, giữ nguyên hai hộp", e["current_rev"] == fresh and read(t, b[0]) == (fresh, rows))
        v = save(t, b[0], L2, fresh, op)
        w, rows = read(t, a[0])
        check("Lưu bằng bản mới thành công", w == v and matches(rows, a17(200), new("a18", "xe-18", [kf(42, 320)])))


def offline():
    # Một việc chỉ có một người gán. Hai máy đăng nhập riêng bằng tài khoản đó.
    t = task("g0")
    a, b = machine("g0"), machine("g0")
    with held(t, a) as (L, old):
        start = time.monotonic()
        while True:
            r = lock(t, *b)
            elapsed = time.monotonic() - start
            if r[0] == 200: break
            result(r, 423, "LEASE_INVALID")
            require(elapsed < 180, "Sau 180 giây máy 2 vẫn chưa có khóa")
            time.sleep(min(3, 180 - elapsed))
        with held(t, b, r) as (L2, v):
            check("Máy 2 nhận khóa sau 60–180 giây", 60 <= elapsed <= 180 and L2 != L and v == old, f"{elapsed:.2f} giây")
            v = save(t, b[0], L2, v, [a18])
        expect("Máy 1 có mạng lại, khóa và phiên bản cũ bị từ chối", patch(t, a[0], L, [a17(96)], v=old), 423, "LEASE_INVALID")
    with held(t, a) as (L3, current):
        w, rows = read(t, a[0])
        check("Máy 1 lấy khóa lại, chỉ còn a18 của máy 2", L3 not in (L, L2) and current == w == v and matches(rows, a18))


def review():
    t = task("g0")
    a, (R, _), (S, _), (other, _) = map(machine, ("g0", "d1", "d2", "g1"))
    A, path = a[0], f"/vam/v1/tasks/{t}"
    body, reason, answer = "Hộp lệch sang trái", "Đặt lại hộp theo xe", "Đã dịch sang phải"
    with held(t, a) as (L, v):
        v = save(t, A, L, v, [a17(96)])
        sent = result(step(t, "submit", A, v=v, lease_id=L))
    check("Nộp cho duyệt 1", (sent["state"], sent["assignee"]) == ("review1", P["d1"]["id"]))
    v, rows = read(t, R)
    check("Duyệt 1 thấy hộp đã nộp", v == sent["task_rev"] and matches(rows, a17(96)))
    d = good("POST", path + "/issues", {"client_op": str(uuid.uuid4()), "task_rev": v,
             "frame": 42, "label_id": "a17", "body": body}, R)
    i = d["issue"]["issue_id"]
    back = result(step(t, "return", R, v=d["task_rev"], reason=reason))
    info = good("GET", path, tok=A)
    check("Trả đúng việc cho người gán", info["task_id"] == t and info["state"] == back["state"] == "rework" and back["assignee"] == P["g0"]["id"])
    issues = lambda tok: good("GET", path + "/issues", tok=tok)["issues"]
    issue, = issues(A)
    anchor = issue["anchor"]
    check("Người gán thấy đúng lỗi, khung và nhãn", issue == d["issue"] and issue["state"] == "open" and
          (anchor["frame"], anchor["label_id"], issue["messages"][0]["body"]) == (42, "a17", body))
    events = good("GET", path + "/events", tok=A)
    check("Sự kiện trả bài ghi đúng lý do", [(e["actor"], e["reason"]) for e in events if e["action"] == "return"] == [(P["d1"]["id"], reason)])
    for suffix in ("", "/annotations", "/issues", "/events"):
        expect("Người cùng dự án ngoài việc không đọc được " + path + suffix, call("GET", path + suffix, tok=other), 403, "FORBIDDEN")
    with held(t, a) as (L, v):
        v = save(t, A, L, v, [move("a17", 1, kf(42, 150))])
        d = good("POST", f"/vam/v1/issues/{i}/answer", {"task_rev": v, "client_op": str(uuid.uuid4()), "body": answer, "lease_id": L}, A)
        sent = result(step(t, "submit", A, v=d["task_rev"], lease_id=L))
    v, rows = read(t, R)
    issue, = issues(R)
    check("Duyệt 1 nhận lại bản sửa và câu trả lời", sent["state"] == "review1" and sent["assignee"] == P["d1"]["id"] and
          v == sent["task_rev"] and matches(rows, a17(150)) and issue["issue_id"] == i and issue["state"] == "answered" and
          [m["body"] for m in issue["messages"]] == [body, answer])
    d = good("POST", f"/vam/v1/issues/{i}/close", {"task_rev": v, "client_op": str(uuid.uuid4()), "body": None}, R)
    passed = result(step(t, "approve", R, v=d["task_rev"]))
    info = good("GET", path, tok=S)
    issue, = issues(S)
    check("Duyệt 2 nhận đúng việc, bản sửa và lỗi đã đóng", passed["assignee"] == P["d2"]["id"] and
          info["state"] == passed["state"] == "review2" and info["permission"]["role"] == "review2" and
          issue["issue_id"] == i and issue["state"] == "closed" and read(t, S) == (passed["task_rev"], rows))


def parallel():
    kinds = ["box2d", "box3d"] * 2
    users = [f"g{i}" for i in range(4)]
    tasks = [task(u, k) for u, k in zip(users, kinds)]
    machines = list(map(machine, users))
    times = [[] for _ in users]
    start, end = Barrier(4, timeout=60), Barrier(4, timeout=60)

    def draw(i):
        t, m, kind = tasks[i], machines[i], kinds[i]
        name = f"xe-{i}"

        def point(j, n):
            n %= 100  # Chạy lâu mà cứ dịch tiếp thì hộp ra ngoài ảnh.
            if kind == "box2d": return kf(40 + j, 80 + 100*i + n + j, 80 + j)
            return {"frame": 40 + j, "center": [10 + i + n/8, j, 0.8],
                    "rotation": [1, 0, 0, 0], "occluded": False, "outside": False}

        def box(key, points):
            if kind == "box2d": return new(key, key, points)
            return new(key, key, [], kind=kind, data={"space": "ego", "size": [4, 1.8, 1.6],
                                                       "excluded_frames": [], "keyframes": points})

        try:
            with held(t, m) as (L, v):
                points = [point(j, 0) for j in range(4)]
                start.wait()
                begin = time.monotonic()
                renew, n = begin + 30, 0
                while True:
                    now = time.monotonic()
                    last = now - begin >= SECONDS
                    if now >= renew:
                        d = result(lock(t, *m, L))
                        require(d["lease_id"] == L and d["task_rev"] == v, "Gia hạn sai khóa hoặc phiên bản")
                        renew = now + 30
                    j = n % 4
                    points[j] = point(j, n)
                    ops = [move(name, n, points[j])] if n else [box(name, points)]
                    # Cứ ba lượt vẽ, sửa rồi xóa một hộp phụ. Đổi khung sau mỗi chu kỳ.
                    cycle, phase = divmod(n, 3)
                    key, frame = f"phu-{i}-{cycle}", cycle % 4
                    if phase == 0 and not last:
                        ops.append(box(key, [point(frame, 150)]))
                    elif phase == 1 and not last:
                        ops.append(move(key, 1, point(frame, 160)))
                    elif phase:
                        ops.append({"op": "delete", "scope": "track", "id": key, "base_rev": phase})
                    if last: end.wait()
                    before = time.monotonic()
                    try: v = save(t, m[0], L, v, ops)
                    finally: times[i].append(time.monotonic() - before)
                    if last: break
                    n += 1
                    time.sleep(max(0, min(begin + SECONDS, before + 1) - time.monotonic()))
                return v, box(name, points)
        except Exception:
            start.abort()
            end.abort()
            raise

    with ThreadPoolExecutor(4) as ex:
        jobs = [ex.submit(draw, i) for i in range(4)]
    samples = sorted(x for row in times for x in row)
    n = len(samples)
    if n:
        print(f"{n} lần lưu, trung bình {sum(samples)/n:.3f} s, p95 {samples[(95*n-1)//100]:.3f} s, lâu nhất {samples[-1]:.3f} s")
    check("Không lần lưu nào quá 5 giây", n > 0 and samples[-1] <= 5, [len(row) for row in times])
    for i, job in enumerate(jobs):
        try:
            v, expected = job.result()
            tok, _ = machine(users[i])
            w, rows = read(tasks[i], tok)
            check(f"{users[i]} {kinds[i]} chỉ có đúng hộp của mình ở khung 40–43",
                  w == v and matches(rows, expected) and rows[expected["id"]]["rev"] == len(times[i]), list(rows))
        except Exception as e:
            check(f"{users[i]} việc {tasks[i]}", False, repr(e))


def prepare():
    run = uuid.uuid4().hex[:8]
    for who in ("ql", "g0", "g1", "g2", "g3", "d1", "d2"):
        P[who] = person(f"nhieu-{run}-{who}")
        tokens.add(P[who]["token"])
    manager, _ = machine("ql")
    pid, sequence = new_project(manager, "Nhiều người cùng dùng", sys.argv[4])
    for who, role in (("g0", "annotator"), ("g1", "annotator"), ("g2", "annotator"), ("g3", "annotator"),
                      ("d1", "review1"), ("d2", "review2")):
        good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": P[who]["id"], "role": role, "active": True}, manager)
    return manager, sequence


tokens = set()
SECONDS = int(sys.argv[5]) if len(sys.argv) > 5 else 120
try:
    M, seq = prepare()
except Exception as e:
    check("Tạo dự án và tài khoản", False, repr(e))
else:
    for title, test in (("Đổi máy", switch), ("Mất mạng, chờ khóa hết hạn thật", offline),
                        ("Trả bài và duyệt lại", review), (f"Bốn người cùng lưu trong {SECONDS} giây", parallel)):
        print("--", title, flush=True)
        try: test()
        except Exception as e: check(title, False, repr(e))
finish()
