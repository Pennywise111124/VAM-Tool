"""TC-01 trên bản thử: sai mật khẩu, phiên hết hạn, cách lưu mật khẩu, bí mật trong log.

python kiem_tra_dang_nhap.py URL DU_AN_COMPOSE
Chạy trên máy có Docker. Khóa ký đọc từ container, chỉ dùng trong bộ nhớ, không in ra.
"""
import base64, hashlib, hmac, json, re, secrets, subprocess, sys, time, urllib.error, urllib.request, uuid

BASE, PROJ = sys.argv[1:3]
op = urllib.request.build_opener(urllib.request.ProxyHandler({})); fails = 0


def call(m, p, js=None, tok=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    try:
        with op.open(urllib.request.Request(BASE + p, json.dumps(js).encode() if js else None, h, method=m), timeout=30) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")


def sh(*a, i=None): return subprocess.run(["docker", *a], input=i, capture_output=True, text=True, encoding="utf-8", errors="replace")
def sql(q): return sh("exec", "-i", f"{PROJ}-mysql-1", "sh", "-c", 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -N xtreme1', i=q).stdout.strip()
def check(n, good, d=""):
    global fails
    fails += not good; print("PASS" if good else "FAIL", "|", n, "|", d)


u = {"username": f"tc01_{uuid.uuid4().hex[:8]}@example.com", "password": "K" + secrets.token_hex(8) + "1a"}
uid = call("POST", "/api/user/register", u)[1]["data"]["user"]["id"]
r = call("POST", "/api/user/login", u); good = r[1]["data"]["token"]; check("Mật khẩu đúng: đăng nhập được", r[1]["code"] == "OK", r[1]["code"])
r = call("POST", "/api/user/login", {**u, "password": u["password"] + "x"}); check("Mật khẩu sai: bị từ chối, không trả token", r[1]["code"] != "OK" and not r[1].get("data"), r[1]["code"])

# Phiên đã hết hạn: cùng khóa ký và có trong user_token, nên chỉ còn hạn dùng là lý do từ chối.
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=")
secret = sh("exec", f"{PROJ}-backend-1", "printenv", "JWT_SECRET").stdout.strip()
clean = re.sub(r"[^A-Za-z0-9+/]", "", secret); clean = clean[:len(clean) // 4 * 4 + (0 if len(clean) % 4 < 2 else len(clean) % 4)]
key = base64.b64decode(clean + "=" * (-len(clean) % 4))
head, body, sig = good.split(".")
claims = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
sign = lambda h, b: b64(hmac.new(key, h + b"." + b, hashlib.sha512).digest())
check("Khóa ký dùng cho phép thử khớp với máy chủ", sign(head.encode(), body.encode()).decode() == sig)


def forged(exp):
    b = b64(json.dumps({**claims, "exp": exp, "jti": secrets.token_hex(6)}).encode()); t = (head.encode() + b"." + b + b"." + sign(head.encode(), b)).decode()
    sql(f"insert into user_token(token,token_type,created_by) values('{t}','GATEWAY',{uid})"); return t


r = call("GET", "/api/user/logged", tok=forged(int(time.time()) + 600)); check("Đối chứng: phiên dựng cùng cách, còn hạn thì dùng được", r[0] == 200, r[0])
r = call("GET", "/api/user/logged", tok=forged(int(time.time()) - 60)); check("Phiên hết hạn 1 phút: bị từ chối", r[0] == 401, f"{r[0]} {r[1].get('code')}")
h = sql(f"select password from user where id={uid}"); check("Mật khẩu lưu dạng băm bcrypt, không phải bản rõ", bool(re.match(r"^(\{bcrypt\})?\$2[aby]\$\d\d\$.{53}$", h)) and u["password"] not in h, h[:7] + "…")
for c in ("backend", "nginx"):
    o = sh("logs", f"{PROJ}-{c}-1"); log = o.stdout + o.stderr
    check(f"Log {c}: không có mật khẩu vừa dùng, không có chuỗi token", u["password"] not in log and "eyJ" not in log, f"{len(log.splitlines())} dòng, {log.count('eyJ')} chuỗi token")
print("KẾT QUẢ:", "ĐẠT" if not fails else f"{fails} KHÔNG ĐẠT"); sys.exit(bool(fails))
