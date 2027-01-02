"""Sao lưu và khôi phục cơ sở dữ liệu cùng kho tệp của một bản VAM chạy bằng Docker Compose. Chỉ cần Python và Docker.

  python sao_luu.py sao-luu   <dự án Compose> <thư mục chứa các bản, ngoài repo>
  python sao_luu.py kiem-tra  <bản sao lưu>
  python sao_luu.py khoi-phuc <bản sao lưu> <dự án Compose> [--ghi-de]

Sao lưu không dừng máy chủ. Mỗi bản là một thư mục có csdl.sql.gz, tep.tar và manifest.json.
Khôi phục chỉ nhận máy vừa cài, chưa ai dùng. --ghi-de thay hết dữ liệu đang có ở máy đích.
Bản sao lưu được nạp vào chỗ tạm, so khớp rồi mới thay, nên máy đích cần đủ chỗ cho cả dữ liệu cũ lẫn mới.
Bản sao lưu có mật khẩu dạng băm và dữ liệu gốc: giữ ở nơi riêng tư, ổ đĩa khác. Tệp .env không nằm trong bản này.
"""
import argparse, gzip, hashlib, json, re, shutil, subprocess, sys, tarfile, tempfile, time
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

DATA, BUCKET, DATABASE = "/bitnami/minio/data", "xtreme1", "xtreme1"
SQL, FILES, MANIFEST = "csdl.sql.gz", "tep.tar", "manifest.json"
# Chỗ tạm khi khôi phục, dùng cho cả cơ sở dữ liệu lẫn kho tệp. MinIO bỏ qua thư mục có dấu gạch dưới.
NEW, OLD = DATABASE + "_moi", DATABASE + "_cu"
# Mỗi dòng dữ liệu là một lệnh INSERT, nhờ vậy đếm và so được từng dòng. --single-transaction đọc tại một thời điểm mà không khóa bảng.
DUMP = ('MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump -uroot --single-transaction --quick --skip-extended-insert --no-autocommit --hex-blob '
        '--skip-dump-date --default-character-set=utf8mb4 --max-allowed-packet=1G ')
ROW = re.compile(rb"^INSERT INTO `([^`]+)`")
# MySQL ghi số -0.0 trong JSON là -0, nạp lại thành 0. Hai cách viết cùng một giá trị nên khi so coi là một.
ZERO = re.compile(rb"(?<=[\[ ,(])-0(?=[,\]})])")


class Loi(Exception): pass


def docker(*args, data=None):
    r = subprocess.run(["docker", *args], input=data, capture_output=True)
    if r.returncode: raise Loi(f"docker {args[0]} lỗi: {r.stderr.decode('utf-8', 'replace').strip()[-600:]}")
    return r.stdout.decode("utf-8", "replace").strip()


def tail(errors):
    """Lỗi của tiến trình con ghi ra tệp tạm, để đường ống đầy không làm treo."""
    errors.seek(0); return errors.read().decode("utf-8", "replace").strip()[-600:]


def container(project, service, required=True):
    ids = docker("ps", "-aq", "--filter", f"label=com.docker.compose.project={project}", "--filter", f"label=com.docker.compose.service={service}").split()
    if len(ids) > 1: raise Loi(f"Dự án {project} có {len(ids)} container {service}, cần đúng một")
    if not ids and required: raise Loi(f"Dự án {project} không có container {service}")
    return ids[0] if ids else None


def running(cid): return docker("inspect", "-f", "{{.State.Running}}", cid) == "true"


def need_running(project, *services):
    found = [container(project, s) for s in services]
    for s, cid in zip(services, found):
        if not running(cid): raise Loi(f"Container {s} của {project} chưa chạy")
    return found


def query(mysql, text, database=DATABASE):
    out = docker("exec", "-i", mysql, "sh", "-c", f'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -N --default-character-set=utf8mb4 {database}', data=text.encode())
    return [line.split("\t") for line in out.splitlines()]


def dump(mysql, out=None, database=DATABASE):
    """Đọc cơ sở dữ liệu, trả số dòng và mã so của từng bảng. Mã so không phụ thuộc thứ tự dòng."""
    errors = tempfile.TemporaryFile(); p = subprocess.Popen(["docker", "exec", mysql, "sh", "-c", DUMP + database], stdout=subprocess.PIPE, stderr=errors)
    tables, schema, last = {}, hashlib.sha256(), b""
    for line in p.stdout:
        if out: out.write(line)
        m = ROW.match(line)
        if m:
            t = tables.setdefault(m[1].decode(), [0, 0]); t[0] += 1
            t[1] = (t[1] + int.from_bytes(hashlib.sha256(ZERO.sub(b"0", line)).digest(), "big")) % (1 << 256)
        elif line.startswith(b"CREATE TABLE "): tables.setdefault(line.split(b"`")[1].decode(), [0, 0]); schema.update(line)
        elif not line.startswith(b"--"): schema.update(re.sub(rb" AUTO_INCREMENT=\d+", b"", line))
        if line.strip(): last = line
    if p.wait() or not last.startswith(b"-- Dump completed"): raise Loi("mysqldump không đọc hết cơ sở dữ liệu: " + tail(errors))
    return {"tables": {k: {"rows": n, "digest": f"{d:064x}"} for k, (n, d) in sorted(tables.items())}, "schema": schema.hexdigest()}


def objects(stream):
    """Đọc luồng tar của kho tệp. MinIO giữ mỗi đối tượng trong một thư mục có xl.meta."""
    found, total, digest = set(), 0, 0
    with tarfile.open(fileobj=stream, mode="r|", bufsize=1 << 20) as tar:
        for m in tar:
            if not m.isfile(): continue
            h, f = hashlib.sha256(m.name.encode() + b"\0"), tar.extractfile(m)
            while block := f.read(1 << 20): h.update(block)
            total += m.size; digest = (digest + int.from_bytes(h.digest(), "big")) % (1 << 256)
            if m.name.endswith("/xl.meta"): found.add(m.name[len(BUCKET) + 1:-len("/xl.meta")])
    return found, {"objects": len(found), "bytes": total, "digest": f"{digest:064x}"}


def in_volume(minio, script, **k):
    """Chạy lệnh trên vùng lưu của MinIO bằng chính image đó, không mạng. Dùng khi MinIO đang dừng."""
    image = docker("inspect", "-f", "{{.Image}}", minio)
    return subprocess.Popen(["docker", "run", "--rm", "-i", "--network", "none", "--volumes-from", minio, "--entrypoint", "sh", image, "-c", script], **k)


def referenced(mysql, database=DATABASE):
    """Tệp mà cơ sở dữ liệu đang trỏ tới. Tệp tạm chưa gắn vào nhãn không tính, vì máy chủ tự dọn."""
    have = {r[0] for r in query(mysql, f"SELECT table_name FROM information_schema.tables WHERE table_schema='{database}'")}
    parts = [f"SELECT path FROM `file` WHERE bucket_name='{BUCKET}'"]
    if "vam_label_version" in have: parts += ["SELECT asset_key FROM vam_label_version WHERE asset_key IS NOT NULL", "SELECT manifest_uri FROM vam_snapshot"]
    if "vam_upload" in have: parts.append("SELECT object_key FROM vam_upload WHERE used_at IS NOT NULL")
    return {r[0].lstrip("/") for r in query(mysql, " UNION ".join(parts), database)}


def unknown(mysql, minio, tables):
    """Số tệp trong kho mà cơ sở dữ liệu không trỏ tới. Dataset mẫu của máy vừa cài đều được trỏ tới nên không tính."""
    names = docker("exec", minio, "sh", "-c", f"cd {DATA} && if [ -d {BUCKET} ]; then find {BUCKET} -type f -print0; fi").split("\0")
    paths = [PurePosixPath(n[len(BUCKET) + 1:]) for n in names if n]
    # Đối tượng lớn có thêm tệp phần nằm dưới thư mục có xl.meta, chỉ đếm một lần.
    whole = {p.parent for p in paths if p.name == "xl.meta"}
    found = whole | {p for p in paths if p.name != "xl.meta" and not (p.name.startswith("part.") and p.parent.parent in whole)}
    return len({str(p) for p in found} - (referenced(mysql) if "file" in tables else set()))


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20): h.update(block)
    return h.hexdigest()


def summary(info):
    t = info["database"]["tables"]; f = info["files"]
    names = {"user": "tài khoản", "vam_project": "dự án", "vam_member": "vai", "vam_task": "việc", "vam_label_ref": "nhãn", "vam_label_version": "phiên bản nhãn", "vam_event": "sự kiện", "vam_snapshot": "bản nghiệm thu"}
    print("  " + ", ".join(f"{t[k]['rows']} {v}" for k, v in names.items() if k in t))
    print(f"  {len(t)} bảng, {sum(x['rows'] for x in t.values())} dòng. {f['objects']} tệp, {f['bytes'] / 1e6:.1f} MB")


def backup(project, folder):
    folder = Path(folder).resolve()
    if any((p / ".git").exists() for p in (folder, *folder.parents)): raise Loi("Bản sao lưu có dữ liệu riêng, hãy đặt ngoài repo")
    mysql, minio = need_running(project, "mysql", "minio"); start = time.time(); at = datetime.now(timezone.utc)
    folder.mkdir(parents=True, exist_ok=True)
    size = int(docker("exec", minio, "du", "-sb", f"{DATA}/{BUCKET}").split()[0])
    rows = int(query(mysql, f"SELECT COALESCE(SUM(data_length),0) FROM information_schema.tables WHERE table_schema='{DATABASE}'")[0][0])
    need = int((size + rows) * 1.1) + (200 << 20)
    if shutil.disk_usage(folder).free < need: raise Loi(f"Ổ đĩa cần còn trống ít nhất {need / 1e9:.1f} GB")
    final = folder / f"{project}-{at:%Y%m%d-%H%M%S}"; tmp = folder / (final.name + ".dang-ghi"); tmp.mkdir()
    try:
        print("Đọc cơ sở dữ liệu", flush=True)
        with gzip.open(tmp / SQL, "wb", compresslevel=6) as out: database = dump(mysql, out)
        # Tệp đọc sau cơ sở dữ liệu. Tệp đã gắn vào nhãn không bị ghi đè hay xóa, nên mọi tệp bản ghi trỏ tới đều có mặt.
        refs = referenced(mysql)
        print("Chép kho tệp", flush=True)
        with open(tmp / FILES, "wb") as out:
            r = subprocess.run(["docker", "exec", minio, "tar", "-C", DATA, "-cf", "-", BUCKET], stdout=out, stderr=subprocess.PIPE)
        # Mã 1 với hai thông báo này là có tệp mới hoặc tệp tạm vừa được dọn. Tệp đang được trỏ tới mà mất thì không nhận.
        for line in r.stderr.decode("utf-8", "replace").splitlines():
            gone = re.fullmatch(rf"tar: {BUCKET}/(.*): File removed before we read it", line)
            if gone and not any((gone[1] + "/").startswith(k + "/") for k in refs) or line.endswith(": file changed as we read it"): continue
            if "Exiting with failure status due to previous errors" not in line: raise Loi("Không chép được kho tệp: " + line)
        if r.returncode > 1: raise Loi(f"Không chép được kho tệp, tar trả mã {r.returncode}")
        with open(tmp / FILES, "rb") as f: found, files = objects(f)
        missing = sorted(refs - found)
        image = container(project, "backend", False)
        charset = query(mysql, f"SELECT default_character_set_name, default_collation_name FROM information_schema.schemata WHERE schema_name='{DATABASE}'")[0]
        version = query(mysql, "SELECT version FROM flyway_schema_history WHERE success=1 ORDER BY installed_rank DESC LIMIT 1")
        info = {"format": 1, "project": project, "at": at.isoformat(timespec="seconds"), "charset": charset, "migration": version[0][0] if version else None,
                "backend": docker("inspect", "-f", "{{.Config.Image}} {{.Image}}", image) if image else None,
                "database": database, "files": files, "referenced": len(refs), "missing": missing, "sha256": {n: sha(tmp / n) for n in (SQL, FILES)}}
        info["seconds"] = round(time.time() - start, 1)
        (tmp / MANIFEST).write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.rename(final)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True); raise
    summary(info)
    if missing: print(f"  CẢNH BÁO: {len(missing)} tệp được trỏ tới nhưng không có trong kho ngay từ trước, xem 'missing' trong {MANIFEST}")
    print(f"Xong sau {info['seconds']} giây: {final}")


def verify(path):
    path = Path(path)
    if not (path / MANIFEST).is_file(): raise Loi(f"Không thấy {MANIFEST} trong {path}")
    info = json.loads((path / MANIFEST).read_text(encoding="utf-8"))
    if info.get("format") != 1: raise Loi("Công cụ này không đọc được dạng bản sao lưu đó")
    for name in (SQL, FILES):
        if not (path / name).is_file() or sha(path / name) != info["sha256"][name]: raise Loi(f"{name} bị thiếu hoặc hỏng, không dùng bản này")
    print(f"Bản {info['project']} lúc {info['at']}, migration V{info['migration']}, máy chủ {info['backend']}"); summary(info)
    return info


def compare(want, got):
    """Nêu các bảng khác nhau, hoặc danh sách rỗng."""
    a, b = want["tables"], got["tables"]; none = {"rows": 0, "digest": "-"}
    wrong = [f"{t}: {a.get(t, none)['rows']} và {b.get(t, none)['rows']} dòng" for t in sorted(a.keys() | b.keys()) if a.get(t) != b.get(t)]
    return wrong + (["cấu trúc bảng"] if want["schema"] != got["schema"] else [])


def wait_healthy(cid, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if docker("inspect", "-f", "{{if not .State.Running}}stopped{{else if .State.Health}}{{.State.Health.Status}}{{else}}healthy{{end}}", cid) == "healthy": return
        time.sleep(2)
    raise Loi(f"Container {cid} chưa sẵn sàng sau {seconds} giây, xem docker logs {cid}")


def used(mysql, minio):
    """Nêu dữ liệu đang có ở máy đích. Bản vừa cài có sẵn tài khoản admin chưa ai dùng và hai dataset mẫu, có gì hơn thế là máy đã được dùng."""
    have = {t[0] for t in query(mysql, f"SELECT table_name FROM information_schema.tables WHERE table_schema='{DATABASE}'")}; full = []
    for t, name, where in (("user", "tài khoản", "id<>1 OR last_login_at IS NOT NULL"), ("vam_project", "dự án", "1=1"), ("dataset", "dataset", "created_by IS NOT NULL AND created_by<>1")):
        if t in have and (n := query(mysql, f"SELECT COUNT(*) FROM `{t}` WHERE {where}")[0][0]) != "0": full.append(f"{n} {name}")
    # MySQL có thể vừa cài lại trong khi kho tệp còn của bản cũ, nên phải xem riêng kho tệp.
    left = docker("exec", minio, "sh", "-c", f"cd {DATA} && ls -d {NEW} {OLD} 2>/dev/null || true")
    if left or tables(mysql, NEW) or tables(mysql, OLD): full.append("phần dở của lần khôi phục bị ngắt")
    if n := unknown(mysql, minio, have): full.append(f"{n} tệp trong kho mà cơ sở dữ liệu không trỏ tới")
    return full


def tables(mysql, database):
    return [r[0] for r in query(mysql, f"SELECT table_name FROM information_schema.tables WHERE table_schema='{database}'", "")]


def on_disk(minio, script, message):
    errors = tempfile.TemporaryFile(); p = in_volume(minio, script, stdin=subprocess.DEVNULL, stderr=errors)
    if p.wait(): raise Loi(f"{message}: {tail(errors)}")


def tidy(mysql, minio):
    """Dọn phần dở của lần khôi phục bị ngắt. Kho tệp được tráo trước cơ sở dữ liệu, nên bảng mới còn ở chỗ tạm thì trả lại kho cũ. Gọi khi MinIO đang dừng."""
    back = f"if [ -d {OLD} ]; then rm -rf {BUCKET} && mv {OLD} {BUCKET}; fi && " if tables(mysql, NEW) else ""
    on_disk(minio, f"cd {DATA} && {back}rm -rf {OLD} {NEW}", "Không dọn được kho tệp")
    query(mysql, f"DROP DATABASE IF EXISTS `{OLD}`; DROP DATABASE IF EXISTS `{NEW}`;", "")


def restore(path, project, overwrite):
    info = verify(path); path = Path(path); start = time.time()
    mysql, minio, redis = need_running(project, "mysql", "minio", "redis"); backend = container(project, "backend", False)
    def refuse():
        if not overwrite and (full := used(mysql, minio)): raise Loi(f"Máy đích {project} đã có dữ liệu: {', '.join(full)}. Muốn xóa hết dữ liệu ở đó để khôi phục thì thêm --ghi-de")
    refuse()
    was_up = bool(backend) and running(backend); loaded = swapped = dirty = False
    try:
        if was_up: print("Dừng backend của máy đích", flush=True); docker("stop", backend)
        # Có thể có người vừa ghi vào trước khi backend dừng.
        refuse()
        docker("stop", minio)
        try:
            dirty = True; tidy(mysql, minio)
            try:
                # Nạp vào chỗ tạm và so xong mới tráo, lỗi giữa chừng thì dữ liệu đang có ở máy đích còn nguyên.
                print("Nạp cơ sở dữ liệu", flush=True)
                charset, collation = info["charset"]
                query(mysql, f"CREATE DATABASE `{NEW}` CHARACTER SET {charset} COLLATE {collation};", "")
                errors = tempfile.TemporaryFile(); p = subprocess.Popen(["docker", "exec", "-i", mysql, "sh", "-c", f'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot --default-character-set=utf8mb4 --max-allowed-packet=1G {NEW}'], stdin=subprocess.PIPE, stderr=errors)
                feed(p, errors, gzip.open(path / SQL, "rb"), "Không nạp được cơ sở dữ liệu")
                wrong = compare(info["database"], dump(mysql, database=NEW))
                if wrong: raise Loi("Cơ sở dữ liệu sau khi nạp khác bản sao lưu: " + "; ".join(wrong))
                loaded = True
                print("Nạp kho tệp", flush=True)
                errors = tempfile.TemporaryFile()
                feed(in_volume(minio, f"mkdir {DATA}/{NEW} && tar -C {DATA}/{NEW} --strip-components=1 -xf -", stdin=subprocess.PIPE, stderr=errors), errors, open(path / FILES, "rb"), "Không nạp được kho tệp")
                p = in_volume(minio, f"tar -C {DATA} --transform 's,^{NEW},{BUCKET},' -cf - {NEW}", stdout=subprocess.PIPE); found, files = objects(p.stdout); p.stdout.read()
                if p.wait() or files != info["files"]: raise Loi(f"Kho tệp sau khi nạp khác bản sao lưu: {files['objects']} và {info['files']['objects']} tệp")
                if new := referenced(mysql, NEW) - found - set(info["missing"]): raise Loi(f"{len(new)} tệp được trỏ tới mà không có trong kho, trong khi lúc sao lưu có đủ")
                # Phiên đăng nhập và khóa sửa trong bản sao lưu đã cũ.
                query(mysql, "DELETE FROM user_token WHERE token_type='GATEWAY';", NEW)
                if "vam_task" in info["database"]["tables"]: query(mysql, "UPDATE vam_task SET lease_owner=NULL, lease_until=NULL, lease_id=NULL, session_ref=NULL, tab_id=NULL;", NEW)
                print("Thay dữ liệu của máy đích", flush=True)
                query(mysql, f"CREATE DATABASE `{OLD}`; CREATE DATABASE IF NOT EXISTS `{DATABASE}`; ALTER DATABASE `{DATABASE}` CHARACTER SET {charset} COLLATE {collation};", "")
                if (said := docker("exec", redis, "redis-cli", "PING")) != "PONG": raise Loi(f"Redis không trả lời: {said}")
                on_disk(minio, f"cd {DATA} && mkdir -p {BUCKET} && mv {BUCKET} {OLD} && mv {NEW} {BUCKET}", "Không thay được kho tệp")
                # Một lệnh RENAME đổi mọi bảng cùng lúc, lỗi ở bảng nào thì MySQL trả lại tất cả.
                moves = [f"`{DATABASE}`.`{t}` TO `{OLD}`.`{t}`" for t in tables(mysql, DATABASE)] + [f"`{NEW}`.`{t}` TO `{DATABASE}`.`{t}`" for t in tables(mysql, NEW)]
                query(mysql, f"RENAME TABLE {', '.join(moves)};", "")
            finally:
                # Hỏi chính cơ sở dữ liệu, vì lệnh có thể bị ngắt ngay sau khi RENAME đã xong.
                swapped = loaded and not tables(mysql, NEW)
                tidy(mysql, minio); dirty = False
        finally: docker("start", minio)
        wait_healthy(minio, 120)
        # Redis còn giữ dữ liệu của bản trước.
        if (said := docker("exec", redis, "redis-cli", "FLUSHALL")) != "OK": raise Loi(f"Không xóa được Redis: {said}")
    except BaseException:
        if swapped: print("Dữ liệu của bản sao lưu đã vào máy đích nhưng bước sau đó lỗi, nên backend vẫn dừng. Sửa lỗi rồi chạy lại lệnh này với --ghi-de.", file=sys.stderr)
        elif dirty: print("Chưa trả lại được dữ liệu cũ của máy đích nên backend vẫn dừng, đừng bật tay. Sửa lỗi rồi chạy lại lệnh này với --ghi-de.", file=sys.stderr)
        elif was_up: print("Dữ liệu cũ của máy đích còn nguyên. Bật lại backend", file=sys.stderr, flush=True); docker("start", backend)
        raise
    if was_up: print("Bật lại backend", flush=True); docker("start", backend); wait_healthy(backend, 300)
    print(f"Khôi phục xong sau {time.time() - start:.1f} giây. Số dòng, nội dung từng bảng và từng tệp khớp bản sao lưu. Mọi người cần đăng nhập lại.")
    if not was_up: print("Backend của máy đích đang không chạy, hãy tự bật khi sẵn sàng.")


def feed(p, errors, source, message):
    """Đưa tệp vào tiến trình. Tiến trình dừng sớm thì báo lỗi của chính nó, tệp nguồn hỏng thì dừng tiến trình."""
    with source:
        try:
            while block := source.read(1 << 20):
                try: p.stdin.write(block)
                except OSError: break
        except BaseException: p.kill(); raise
        try: p.stdin.close()
        except OSError: pass
    if p.wait(): raise Loi(f"{message}: {tail(errors)}")


def main():
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description="Sao lưu và khôi phục VAM"); s = a.add_subparsers(dest="lenh", required=True)
    b = s.add_parser("sao-luu"); b.add_argument("du_an"); b.add_argument("thu_muc")
    k = s.add_parser("kiem-tra"); k.add_argument("ban")
    r = s.add_parser("khoi-phuc"); r.add_argument("ban"); r.add_argument("du_an"); r.add_argument("--ghi-de", action="store_true")
    o = a.parse_args()
    try:
        if o.lenh == "sao-luu": backup(o.du_an, o.thu_muc)
        elif o.lenh == "kiem-tra": verify(o.ban); print("Bản sao lưu còn nguyên")
        else: restore(o.ban, o.du_an, o.ghi_de)
    except Loi as e: sys.exit(f"LỖI: {e}")


if __name__ == "__main__": main()
