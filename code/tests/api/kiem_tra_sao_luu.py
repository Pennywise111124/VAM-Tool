"""TC-46. Chạy sau kiem_tra_du_an, kiem_tra_luu_nhan và kiem_tra_duyet trên dữ liệu giả.
python kiem_tra_sao_luu.py <URL nguồn> <dự án-mysql-1> <trạng thái> <đoạn mẫu> <URL đích> <dự án đích trống> <nơi lưu ngoài repo>
"""
import json, re, shutil, subprocess, sys, tempfile, time, uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from threading import Event

import chung
from chung import (BASE, DB, P, call, check, finish, free, good, kf, labels, lock, login,
                   new, new_project, new_task, patch, rev, sql, st)

D, URL, dest, folder = sys.argv[4:]
root = Path(__file__).resolve().parents[3]
tool = root / "code/tools/sao_luu.py"
src = DB.removesuffix("-mysql-1")
out = Path(folder).resolve()
if (DB != src + "-mysql-1" or src == dest or BASE.rstrip("/").lower() == URL.rstrip("/").lower()
        or any(not re.fullmatch("[a-z0-9][a-z0-9_-]*", p) or p in ("vam", "vamdev", "vamthu") for p in (src, dest))):
    sys.exit("Chỉ dùng hai dự án Compose thử riêng và hai địa chỉ khác nhau")
if any(p == root or (p / ".git").exists() for p in (out, *out.parents)):
    sys.exit("Đặt bản sao lưu ngoài repo")


def need(name, ok, detail=""):
    check(name, bool(ok), detail)
    if not ok: finish()


def machine(project):
    ids = subprocess.check_output(["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project]).split()
    result = {}
    for cid in ids:
        data = json.loads(subprocess.check_output(["docker", "inspect", cid.decode()]))[0]
        service = data["Config"]["Labels"]["com.docker.compose.service"]
        if service not in ("mysql", "redis", "minio", "backend", "frontend", "nginx"): continue
        if service in result or not data["State"]["Running"]: sys.exit(f"Kiểm tra lại {project}/{service}")
        result[service] = data
    need(f"{project} đủ sáu dịch vụ", len(result) == 6)
    return result


def volumes(machine):
    paths = {"mysql": "/var/lib/mysql", "redis": "/data", "minio": "/bitnami/minio/data"}
    return {m["Source"] for s, path in paths.items() for m in machine[s]["Mounts"] if m["Destination"] == path}


def run(*args, error=None):
    r = subprocess.run([sys.executable, tool, *args], capture_output=True, encoding="utf-8", errors="replace", timeout=3900)
    ok = r.returncode == 0 if not error else r.returncode == 1 and "LỖI:" in r.stderr and error in r.stderr
    need(f"{args[0]} " + (f"từ chối ({error})" if error else "thành công"), ok, f"mã {r.returncode}" if not ok else "")


def corrupt(path):
    for name in ("csdl.sql.gz", "tep.tar"):
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            copy = shutil.copytree(path, Path(tmp) / "ban")
            with (copy / name).open("r+b") as f:
                b = f.read(1)
                f.seek(0)
                f.write(bytes([b[0] ^ 1]))
            run("kiem-tra", copy, error=name + " bị thiếu hoặc hỏng")


def counts():
    tables = sql("SHOW FULL TABLES WHERE Table_type='BASE TABLE';").splitlines()
    names = [r.split("\t")[0] for r in tables]
    q = " UNION ALL ".join("SELECT COUNT(*) FROM `" + n.replace("`", "``") + "`" for n in names)
    return dict(zip(names, map(int, sql(q + ";").splitlines())))


def read(t, part, tok):
    return good("GET", f"/vam/v1/tasks/{t}/{part}", tok=tok)


def file(path, tok):
    s, b = call("GET", "/vam/v1/" + path, tok=tok, plain=True)
    if s != 200 or not b: raise RuntimeError(f"Không tải được {path}, HTTP {s}")
    return b


def sample(tok):
    data = {kind: labels(t, tok) for kind, t in tasks.items()}
    data["vai"] = good("GET", f"/vam/v1/projects/{st['project_a']}/members", tok=tok)
    data["sự kiện"] = read(issue, "events", tok)
    data["góp ý"] = read(issue, "issues", tok)["issues"]
    data["nghiệm thu"] = read(snapshot, "snapshots", tok)
    data["tệp nghiệm thu"] = file(f"tasks/{snapshot}/snapshots/{snap_rev}", tok)
    t = tasks["mask2d"]
    data["tệp mặt nạ"] = file(f"tasks/{t}/annotations/{mask}/mask", tok)
    data["ảnh"] = file(f"sequences/{st['sequence']}/files/{image}", tok)
    return data


def optional(kind, op):
    t = new_task(seq, kind, M, team)
    lease = lock(t, A, "thu")[1]["data"]["lease_id"]
    try:
        s, r = patch(t, A, lease, [op])
        if s == 422 and r.get("code") == "INVALID_LABEL" and r.get("message") == "This kind cannot be saved yet":
            print(f"CHƯA HỖ TRỢ  {kind} (API từ chối lưu)")
        else:
            check(f"Lưu {kind}", s == 200 and r.get("code") == "OK", s)
            tasks[kind] = t
    finally: free(t, A, "thu", lease)


def save(tok, lease, v, i, x):
    change = {"op": "update", "id": "xe", "base_rev": i, "data": {"keyframes": [kf(42, x)]}}
    s, r = patch(task, tok, lease, [change], v=v)
    if s != 200 or r.get("code") != "OK" or r["data"]["task_rev"] != v + 1:
        raise RuntimeError(f"Lưu lượt {i} lỗi HTTP {s}, {r.get('code')}")
    return v + 1


def backup():
    lease = lock(task, A, "nguon")[1]["data"]["lease_id"]
    stop = Event()
    try:
        r = patch(task, A, lease, [new("xe", "xe-46", [kf(42)])])
        need("Lưu hộp đầu tiên", r[0] == 200 and r[1]["code"] == "OK")
        first = r[1]["data"]["task_rev"]
        saved = []

        def writer():
            v, i, renewed = first, 1, time.monotonic()
            while not stop.is_set():
                if time.monotonic() - renewed > 10:
                    if lock(task, A, "nguon", lease)[0] != 200: raise RuntimeError("Không gia hạn được khóa")
                    renewed = time.monotonic()
                v = save(A, lease, v, i, 96 + i % 100)
                saved.append(time.monotonic())
                i += 1
                stop.wait(.15)

        with ThreadPoolExecutor(1) as pool:
            job = pool.submit(writer)
            started = time.monotonic()
            try:
                run("sao-luu", src, work)
            finally:
                done = time.monotonic()
                stop.set()
            job.result()
        n = sum(started <= at <= done for at in saved)
        need("Lưu song song không lỗi", n > 0 and rev(task) == first + len(saved), n)
        return first
    finally: free(task, A, "nguon", lease)


def state(tok):
    return rev(task), labels(task, tok), read(task, "events", tok)


def ready():
    """Đợi backend của đích trả lời sau khi được bật lại."""
    for _ in range(120):
        try:
            if call("GET", "/vam/v1/projects")[0] == 401: return True
        except (OSError, ValueError): pass
        time.sleep(1)
    return False


def restore(overwrite=False):
    start = time.monotonic()
    run("khoi-phuc", path, dest, *(["--ghi-de"] if overwrite else []))
    got = counts()
    diff = {k: (want.get(k), got.get(k)) for k in want.keys() | got.keys() if want.get(k) != got.get(k)}
    need("Đếm SQL từng bảng sau khi bỏ phiên GATEWAY", not diff, diff)
    need("Không còn phiên GATEWAY", sql("SELECT COUNT(*) FROM user_token WHERE token_type='GATEWAY';") == "0")
    need("Bỏ toàn bộ khóa sửa", sql("""SELECT COUNT(*) FROM vam_task WHERE lease_id IS NOT NULL OR lease_owner IS NOT NULL
        OR lease_until IS NOT NULL OR session_ref IS NOT NULL OR tab_id IS NOT NULL;""") == "0")
    need("Đích từ chối token nguồn", call("GET", "/vam/v1/projects", tok=A)[0] == 401)
    a, m = login("gan"), login("quanly")
    elapsed = time.monotonic() - start
    check("Đăng nhập lại, phục hồi dưới 1 giờ", elapsed < 3600, f"{elapsed:.1f} giây")
    for k, value in sample(m).items(): check(f"Khớp {k}", value == before[k])
    v, content, events = state(a)
    i = v - first + 1
    need("Nhãn và lịch sử cùng mốc lưu", 1 <= i <= latest[0] - first + 1 and content["xe"]["rev"] == i
         and content["xe"]["data"]["keyframes"] == [kf(42, 96 + (i - 1) % 100)]
         and events == latest[2][:len(events)] and sum(e["action"] == "save_labels" for e in events) == i)
    return a, m, (v, content, events)


source, target = machine(src), machine(dest)
need("Đúng MySQL nguồn, cùng image, vùng lưu riêng", source["mysql"]["Name"] == "/" + DB
     and all(source[k]["Image"] == target[k]["Image"] for k in source)
     and len(volumes(source)) >= 3 and len(volumes(target)) >= 3 and volumes(source).isdisjoint(volumes(target)))
target_db = target["mysql"]["Id"]
chung.DB = target_db
need("Đích vừa cài, chưa ai dùng", sql("SELECT (SELECT COUNT(*) FROM user WHERE id<>1 OR last_login_at IS NOT NULL) + (SELECT COUNT(*) FROM vam_project);") == "0")
chung.DB = DB
initial = counts()
out.mkdir(parents=True, exist_ok=True)
work = Path(tempfile.mkdtemp(prefix="tc46-", dir=out))
run("sao-luu", src, root, error="ngoài repo")
run("sao-luu", "tc46-" + uuid.uuid4().hex, work, error="không có container mysql")
need("Không để lại bản dở", not list(work.iterdir()))

M, A = login("quanly"), login("gan")
team = [P[k]["id"] for k in ("gan", "duyet1", "duyet2")]
pid, seq = new_project(M, "TC-46", D)
for uid, role in zip(team, ("annotator", "review1", "review2")):
    good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": uid, "role": role}, M)
# Số -0.0 trong JSON được MySQL ghi ra là -0, có thật trong tư thế xe của Waymo.
sql(f"""UPDATE vam_frame SET pose=CAST('{{"world_from_vehicle":[[1.0,0.0,0.0,0.0],[0.0,1.0,0.0,0.0],[-0.0,0.0,1.0,0.0],[0.0,0.0,0.0,1.0]]}}' AS JSON) WHERE sequence_id={int(seq)} AND idx=42;""")
tasks = {k: st["tasks"][k] for k in ("box2d", "mask2d", "box3d")}
base = {"op": "create", "base_rev": 0, "id": "m1", "source": "manual"}
optional("points3d", base | {"kind": "points3d", "class": "vehicle", "track": "xe-17", "frame": 42,
                            "data": {"cloud": "c42", "instance": 17, "point_count": 3}})
optional("lane", base | {"kind": "lane", "class": "lane", "data": {"space": "world", "centerline": [[0, 0, 0], [10, 0, 0]],
                        "successors": [], "predecessors": [], "neighbors": [], "boundaries": []}})
task = new_task(seq, "box2d", M, team)
for kind, t in tasks.items():
    items = [k for k, x in labels(t, M).items() if x["kind"] == kind]
    check(f"Nguồn có nhãn {kind}", bool(items))
    if kind == "mask2d": mask = next(iter(items), None)
for table, title in (("vam_issue", "góp ý"), ("vam_snapshot", "bản nghiệm thu"), ("vam_event", "sự kiện")):
    check(f"Nguồn có {title}", initial.get(table, 0) > 0)
if chung.fails: finish()
where = f"JOIN vam_task t ON t.id=x.task_id WHERE t.sequence_id={int(st['sequence'])} ORDER BY x.id LIMIT 1"
issue = int(sql("SELECT x.task_id FROM vam_issue x " + where) or 0)
snap = sql("SELECT x.task_id,x.rev FROM vam_snapshot x " + where)
need("Đoạn mẫu có góp ý và bản nghiệm thu", issue and snap)
snapshot, snap_rev = map(int, snap.split())
image = next(a["file_key"] for f in chung.detail(tasks["mask2d"], M)["frames"] for a in f["assets"] if a["asset_key"] == "image")
before = sample(M)
for k, value in before.items(): check(f"Đọc nguồn qua API: {k}", bool(value))
if chung.fails: finish()

gateway = "SELECT COUNT(*) FROM user_token WHERE token_type='GATEWAY';"
tokens = int(sql(gateway))
first = backup()
latest = state(A)
need("Phiên nguồn ổn định qua lúc sao lưu", tokens > 0 and int(sql(gateway)) == tokens)
need("Một bản hoàn chỉnh, không còn .dang-ghi", len(list(work.iterdir())) == 1 and not list(work.glob("*.dang-ghi")))
path = next(work.iterdir())
run("kiem-tra", path)
info = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
need("Đúng nguồn và không thiếu tệp", info["project"] == src and info["missing"] == [])
age = (datetime.now(timezone.utc) - datetime.fromisoformat(info["at"])).total_seconds()
check("Mốc sao lưu trong 24 giờ gần nhất", 0 <= age <= 86400, f"{age:.1f} giây")
want = {k: v["rows"] for k, v in info["database"]["tables"].items()}
want["user_token"] -= tokens
corrupt(path)
run("kiem-tra", path)
baseline = counts()
need("Token cũ vẫn dùng được ở nguồn", call("GET", "/vam/v1/projects", tok=A)[0] == 200)

try:
    chung.BASE, chung.DB = URL.rstrip("/"), target_db
    # Chỉ MySQL được cài lại, kho tệp còn dữ liệu của bản cũ.
    store, old_file = target["minio"]["Id"], "/bitnami/minio/data/xtreme1/tc46-ban-cu"
    shell = lambda script: subprocess.run(["docker", "exec", store, "sh", "-c", script]).returncode
    need("Đặt tệp của bản cũ vào kho đích", shell(f"mkdir {old_file} && echo x > {old_file}/xl.meta") == 0)
    run("khoi-phuc", path, dest, error="1 tệp trong kho")
    need("Từ chối thì giữ nguyên tệp của bản cũ", shell(f"test -f {old_file}/xl.meta && rm -r {old_file}") == 0)
    a, m, restored = restore()
    lease = lock(task, a, "dich")[1]["data"]["lease_id"]
    try:
        save(a, lease, restored[0], restored[1]["xe"]["rev"], 320)
        changed = state(a)
        need("Khóa mới lưu được ở đích", changed[1]["xe"]["data"]["keyframes"] == [kf(42, 320)])
    finally: free(task, a, "dich", lease)
    old = counts()
    run("khoi-phuc", path, dest, error="tài khoản")
    need("Không ghi đè, giữ nguyên dữ liệu đích", counts() == old and state(a) == changed and sample(m) == before)
    # Nạp được hết nhưng so không khớp, là lỗi muộn nhất trước khi thay dữ liệu.
    bad = Path(shutil.copytree(path, work / "ban-loi"))
    wrong = json.loads((bad / "manifest.json").read_text(encoding="utf-8"))
    wrong["files"]["digest"] = "0" * 64
    (bad / "manifest.json").write_text(json.dumps(wrong, ensure_ascii=False), encoding="utf-8")
    same = lambda: counts() == old and state(a) == changed and sample(m) == before
    run("khoi-phuc", bad, dest, "--ghi-de", error="Kho tệp sau khi nạp khác")
    need("Khôi phục lỗi giữa chừng thì dữ liệu đích còn nguyên, backend chạy lại", ready() and same())
    # Lần trước bị ngắt khi đã tráo kho tệp mà chưa tráo cơ sở dữ liệu.
    sql("CREATE DATABASE xtreme1_moi; CREATE TABLE xtreme1_moi.t (i INT);")
    need("Dựng cảnh bị ngắt giữa lúc thay", shell("cd /bitnami/minio/data && mv xtreme1 xtreme1_cu && mkdir xtreme1") == 0)
    run("khoi-phuc", path, dest, error="phần dở của lần khôi phục bị ngắt")
    run("khoi-phuc", bad, dest, "--ghi-de", error="Kho tệp sau khi nạp khác")
    need("Lần chạy sau trả lại kho tệp cũ", ready() and same())
    need("Không để lại chỗ tạm", sql("SHOW DATABASES LIKE 'xtreme1\\_%';") == "" and shell("ls -d /bitnami/minio/data/xtreme1_*") != 0)
    chung.BASE, chung.DB = BASE, DB
    need("Ghi đích không ảnh hưởng nguồn", state(A) == latest and sample(M) == before)
    need("Vẫn đúng bộ đích", all(target[k]["Id"] == v["Id"] for k, v in machine(dest).items()))
    chung.BASE, chung.DB = URL.rstrip("/"), target_db
    a, m, again = restore(True)
    check("Ghi đè trả lại đúng mốc, mất thay đổi ở đích", again == restored and again != changed)
finally:
    chung.BASE, chung.DB = BASE, DB
    end = counts()
    check("Tổng số dòng nguồn không giảm", sum(end.values()) >= max(sum(initial.values()), sum(baseline.values())))
    check("Nguồn giữ nguyên nhãn, lịch sử và tệp", state(A) == latest and sample(M) == before)
finish()
