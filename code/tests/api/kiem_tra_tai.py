"""TC-20 thu nhỏ: nhiều phiên cùng gán nhãn, mỗi phiên một tài khoản và một nhiệm vụ.

Chạy: python kiem_tra_tai.py <địa chỉ> <container MySQL> <tệp trạng thái> [<số phút, mặc định 30>] [<số phiên, mặc định 5>]
Đây là phiên giả lập trên một máy, không thay cho 5 người thật ở TC-20.
Mỗi phiên lặp: lưu một thay đổi, đọc lại, giữ khóa và mở tệp của một khung, nghỉ 2-4 giây giữa hai lần lưu.
"""
import random, secrets, threading
from chung import *

MINUTES, N = (float(sys.argv[4]) if len(sys.argv) > 4 else 30), (int(sys.argv[5]) if len(sys.argv) > 5 else 5)
M, run, times, bad, lost, guard = login("quanly"), uuid.uuid4().hex[:6], {}, [], [], threading.Lock()


def timed(name, send):
    """Gửi một yêu cầu và đo thời gian. Đứt kết nối thì gửi lại đúng yêu cầu đó như trình duyệt, có đếm lại."""
    for turn in range(4):
        start = time.time()
        try: r = send(); break
        except OSError as e:
            with guard: lost.append(f"{name} lúc {time.strftime('%H:%M:%S')}: {e}")
            if turn == 3: r = (0, {"code": "mất kết nối"})
    with guard:
        times.setdefault(name, []).append(time.time() - start)
        if r[0] != 200: bad.append(f"{name}: HTTP {r[0]} {r[1].get('code') if isinstance(r[1], dict) else ''}")
    return r


def worker(i):
    u = person(f"k07_tai{i}_{run}"); tok, uid = u["token"], u["id"]; good("POST", f"/vam/v1/projects/{st['project_a']}/members", {"user_id": uid, "role": "annotator"}, M)
    kind = ("box2d", "box3d")[i % 2]; t = new_task(st["sequence"], kind, M, (uid, P["duyet1"]["id"], P["duyet2"]["id"]))
    return tok, t, kind


def work(who):
    tok, t, kind = who; tab, lease, count, x = "tai-" + uuid.uuid4().hex[:12], None, 0, 0; end = time.time() + MINUTES * 60; beat = 0
    keys = [(f["frame"], a["file_key"]) for f in good("GET", f"/vam/v1/sequences/{st['sequence']}/meta", tok=tok)["frames"] for a in f["assets"]]
    make = lambda v: {"camera": "FRONT", "excluded_frames": [], "keyframes": [kf(42, v)]} if kind == "box2d" else {"space": "ego", "excluded_frames": [], "size": [4, 1.8, 1.6], "keyframes": [{"frame": 42, "center": [12 + v / 100, 1, .8], "rotation": [1, 0, 0, 0], "occluded": False, "outside": False}]}
    task_rev = rev(t)
    while time.time() < end:
        if time.time() - beat > 30: lease = (timed("giữ khóa", lambda: lock(t, tok, tab, lease))[1].get("data") or {}).get("lease_id", lease); beat = time.time()
        x = random.randint(1, 90); count += 1; body = {"kind": kind, "class": "vehicle", "track": "xe-17", "source": "manual", "data": make(x)}
        op_ = {"op": "create", "base_rev": 0, "id": "tai"} | body if count == 1 else {"op": "update", "base_rev": count - 1, "id": "tai", "data": {"keyframes": make(x)["keyframes"]}}
        cid = str(uuid.uuid4()); r = timed("lưu", lambda: patch(t, tok, lease, [op_], cid, task_rev))
        if r[0] != 200: count -= 1; task_rev = rev(t); time.sleep(2); continue
        task_rev = r[1]["data"]["task_rev"]
        if count % 5 == 0:
            r = timed("đọc nhãn", lambda: call("GET", f"/vam/v1/tasks/{t}/annotations", tok=tok)); one = r[1]["data"]["labels"][0] if r[0] == 200 else None
            if one and (one["rev"] != count or one["data"] != one["data"] | make(x)): bad.append(f"việc {t}, lần lưu {count}: đọc lại rev {one['rev']}, {json.dumps(one['data'])}, đã gửi {json.dumps(make(x))}")
            f = random.choice(keys)[1]; timed("mở tệp", lambda: call("GET", f"/vam/v1/sequences/{st['sequence']}/files/{f}", tok=tok, plain=True))
        time.sleep(random.uniform(2, 4))
    free(t, tok, tab, lease); return t, count, task_rev


with ThreadPoolExecutor(N) as ex: crew = list(ex.map(worker, range(N)))
check("Mỗi phiên một tài khoản, một nhiệm vụ", len({t for _, t, _ in crew}) == N, f"{N} phiên, {MINUTES:g} phút")
start = time.time()
with ThreadPoolExecutor(N) as ex: done = list(ex.map(work, crew))
for name, v in times.items(): v = sorted(v); print(f"      {name}: {len(v)} lần, trung vị {v[len(v) // 2] * 1000:.0f} ms, p95 {v[min(len(v) - 1, int(len(v) * .95))] * 1000:.0f} ms, lâu nhất {v[-1] * 1000:.0f} ms")
check("Không yêu cầu nào lỗi", not bad, "; ".join(bad[:5]))
check("Không lần nào đứt kết nối", not lost, f"{len(lost)} lần, đều đã gửi lại; " + "; ".join(lost[:3]) if lost else "")
check("Số lần lưu khớp phiên bản và lịch sử trong cơ sở dữ liệu", all(int(sql(f"SELECT rev FROM vam_label_ref WHERE task_id={t};")) == n == int(sql(f"SELECT COUNT(*) FROM vam_label_version v JOIN vam_label_ref l ON l.id=v.label_id WHERE l.task_id={t};")) and rev(t) == r for t, n, r in done), sum(n for _, n, _ in done))
v = sorted(times["lưu"]); check("Lưu dưới 0,5 giây ở p95 (NFR-04)", v[int(len(v) * .95)] < .5)
print(f"      chạy {(time.time() - start) / 60:.1f} phút"); finish()
