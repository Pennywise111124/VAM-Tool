"""K06: kiểm tra đăng ký, đăng xuất, xóa tài khoản và truy cập kho tệp ẩn danh.

python kiem_tra_tai_khoan.py URL mo   TEP_TRANG_THAI   # khi cho đăng ký
python kiem_tra_tai_khoan.py URL dong TEP_TRANG_THAI   # sau khi khởi động lại với VAM_REGISTER_ENABLED=false
Tài khoản giả, mật khẩu ngẫu nhiên. Tệp trạng thái chứa mật khẩu nên không đưa vào evidence.
"""
import json, secrets, sys, urllib.error, urllib.request, uuid

BASE, PHASE, STATE = sys.argv[1:4]
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
fails = 0


def call(m, p, js=None, tok=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    req = urllib.request.Request(BASE + p, json.dumps(js).encode() if js is not None else None, h, method=m)
    try:
        with op.open(req, timeout=30) as r: st, b = r.status, r.read()
    except urllib.error.HTTPError as e: st, b = e.code, e.read()
    try: return st, json.loads(b)
    except ValueError: return st, {}


def ok(r): return r[0] == 200 and r[1].get("code") == "OK"
def short(r): return f"HTTP {r[0]} {r[1].get('code', '')} {r[1].get('message') or ''}".strip()
def check(n, good, d=""):
    global fails
    fails += not good; print("PASS" if good else "FAIL", "|", n, "|", d)


def new(): return {"username": f"k06_{uuid.uuid4().hex[:8]}@example.com", "password": "K" + secrets.token_hex(8) + "1a"}
def login(u): return call("POST", "/api/user/login", u)
def me(t): return call("GET", "/api/user/logged", tok=t)


if PHASE == "mo":
    u, v = new(), new()
    ru, rv = call("POST", "/api/user/register", u), call("POST", "/api/user/register", v)
    check("Cho đăng ký: tạo được hai tài khoản giả", ok(ru) and ok(rv), short(ru))
    a, b = login(u)[1]["data"]["token"], login(u)[1]["data"]["token"]
    check("Hai lần đăng nhập liền nhau cho hai phiên khác nhau", a != b)
    check("Phiên A và B đều dùng được", ok(me(a)) and ok(me(b)))
    r = call("GET", "/api/user/logout", tok=a); check("Đăng xuất phiên A", ok(r), short(r))
    r = me(a); check("Phiên A bị từ chối sau đăng xuất", r[0] == 401, short(r))
    r = call("GET", "/api/user/logged?token=" + a); check("Phiên A bị từ chối cả khi gửi token trên URL", r[0] == 401, short(r))
    r = me(b); check("Phiên B vẫn dùng được", ok(r), short(r))
    vid = rv[1]["data"]["user"]["id"]
    for path in ("/api/user/delete", "/api/user/delete/"):
        r = call("POST", path, {"userIds": [vid]}, b); check(f"Người dùng thường bị từ chối xóa tài khoản khác ({path})", r[0] == 403 and r[1].get("code") == "FORBIDDEN", short(r))
    r = login(v); check("Tài khoản bị nhắm tới vẫn đăng nhập được", ok(r), short(r))
    json.dump(u, open(STATE, "w"))
else:
    n = new()
    r = call("POST", "/api/user/register", n); check("Tắt đăng ký: API từ chối", not ok(r), short(r))
    r = login(n); check("Tắt đăng ký: không có tài khoản nào được tạo", not ok(r), short(r))
    r = login(json.load(open(STATE))); check("Tắt đăng ký: tài khoản cũ vẫn đăng nhập được", ok(r), short(r))
r = call("GET", "/minio/xtreme1/?list-type=2"); check("Người ẩn danh không liệt kê được kho tệp", r[0] == 403, f"HTTP {r[0]}")
print("KẾT QUẢ:", "ĐẠT" if not fails else f"{fails} KHÔNG ĐẠT"); sys.exit(bool(fails))
