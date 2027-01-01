"""TC-01: tài khoản do Lead cấp phải đổi mật khẩu tạm trước phiên đầu tiên, tài khoản có sẵn không bị ảnh hưởng.

python kiem_tra_mat_khau.py <địa chỉ> <container MySQL> <tệp trạng thái>
Cần chạy kiem_tra_du_an.py trước. Tài khoản giả, mật khẩu ngẫu nhiên.
"""
import re
from chung import *

run = uuid.uuid4().hex[:6]; pw = lambda: "K" + uuid.uuid4().hex[:16] + "1a"
enter = lambda name, p: call("POST", "/user/login", {"username": name, "password": p})
first = lambda name, p, n: call("POST", "/user/first-password", {"username": name, "password": p, "newPassword": n})
row = lambda uid: sql(f"SELECT must_change_password, password FROM user WHERE id={uid};").split("\t")
tokens = lambda uid: int(sql(f"SELECT COUNT(*) FROM user_token WHERE created_by={uid};"))


def refused(n, r, code):
    check(n, r[1].get("code") == code and not r[1].get("data"), f"HTTP {r[0]} {r[1].get('code')} {r[1].get('message')}")


def account(n, p=None):
    u = {"username": f"mk_{n}_{run}@example.com", "password": p or pw()}
    return u["username"], u["password"], good("POST", "/vam/v1/accounts", u, login("lead"))["user_id"]


# Tài khoản có sẵn
check("Lead vẫn đăng nhập được", enter(P["lead"]["username"], P["lead"]["password"])[1].get("code") == "OK")
who = P["gan"]; gid = who["id"]
check("Tài khoản đã đổi mật khẩu đăng nhập được", enter(who["username"], who["password"])[1].get("code") == "OK")
refused("Tài khoản đã có mật khẩu riêng không đi đường đổi lần đầu được", first(who["username"], who["password"], pw()), "INVALID_STATE")
check("Mật khẩu của tài khoản đó không đổi", enter(who["username"], who["password"])[1].get("code") == "OK")
col = sql("SELECT IS_NULLABLE, COLUMN_DEFAULT FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='xtreme1' AND TABLE_NAME='user' AND COLUMN_NAME='must_change_password';").split("\t")
check("Mặc định của cột là không bắt đổi, nên tài khoản cũ giữ nguyên", col == ["NO", "0"], col)

# Tài khoản mới
name, temp, uid = account("a"); mine = pw()
check("Tài khoản Lead vừa cấp được đánh dấu phải đổi", row(uid)[0] == "1")
refused("Đăng nhập bằng mật khẩu tạm: chưa có phiên", enter(name, temp), "PASSWORD_CHANGE_REQUIRED")
refused("Sai mật khẩu thì không lộ là phải đổi", enter(name, temp + "x"), "USERNAME_AND_PASSWORD_NOT_MATCH")
refused("Đổi với mật khẩu tạm sai", first(name, temp + "x", mine), "USERNAME_AND_PASSWORD_NOT_MATCH")
refused("Đổi cho tài khoản không có", first("khong_co_" + name, temp, mine), "USER_NOT_REGISTER")
refused("Mật khẩu mới trùng mật khẩu tạm", first(name, temp, temp), "PARAM_ERROR")
for n, bad in {"quá ngắn": "a1b2c3", "không có số": "matkhaudaidai", "không có chữ": "1234567890", "quá 64 ký tự": "a1" * 33, "để trống": "", "thiếu": None}.items():
    refused(f"Mật khẩu mới {n}", first(name, temp, bad), "PARAM_ERROR")
check("Sau các lần bị từ chối: vẫn phải đổi, chưa có phiên nào", row(uid)[0] == "1" and tokens(uid) == 0)

with ThreadPoolExecutor(8) as pool:
    old = [pool.submit(enter, name, temp) for _ in range(4)]
    rs = list(pool.map(lambda i: (mine + str(i), first(name, temp, mine + str(i))), range(4)))
won = [(p, r) for p, r in rs if r[1].get("code") == "OK"]; lost = [r[1].get("code") for _, r in rs if r[1].get("code") != "OK"]
check("Bốn yêu cầu đổi cùng lúc: đúng một thành công", len(won) == 1 and set(lost) <= {"INVALID_STATE", "USERNAME_AND_PASSWORD_NOT_MATCH"}, lost)
late = [f.result()[1].get("code") for f in old]
check("Đăng nhập bằng mật khẩu tạm đúng lúc đang đổi: không lần nào có phiên", set(late) <= {"PASSWORD_CHANGE_REQUIRED", "USERNAME_AND_PASSWORD_NOT_MATCH"}, late)
check("Chỉ có một phiên được cấp", tokens(uid) == 1)
own, r = won[0]; tok = r[1]["data"]["token"]
check("Câu trả lời không có mật khẩu", "password" not in r[1]["data"]["user"] and own not in json.dumps(r[1]))
check("Phiên vừa nhận dùng được cho đường gốc và đường VAM", call("GET", "/user/logged", tok=tok)[0] == 200 and call("GET", "/vam/v1/me", tok=tok)[0] == 200)
flag, digest = row(uid)
check("Không còn phải đổi, mật khẩu mới lưu dạng băm", flag == "0" and re.match(r"^(\{bcrypt\})?\$2[aby]\$", digest) and own not in digest, digest[:7] + "…")
check("Đăng nhập bằng mật khẩu mới được", enter(name, own)[1].get("code") == "OK")
refused("Mật khẩu tạm hết tác dụng khi đăng nhập", enter(name, temp), "USERNAME_AND_PASSWORD_NOT_MATCH")
refused("Mật khẩu tạm hết tác dụng khi đổi", first(name, temp, pw()), "USERNAME_AND_PASSWORD_NOT_MATCH")

# Bcrypt chỉ đọc 72 byte đầu, nên phần khác nhau phía sau không tính là đổi
long = "a1" + "đ" * 40; other, _, _ = account("c", long)
refused("Mật khẩu mới chỉ khác từ byte 73 trở đi", first(other, long, long + "x"), "PARAM_ERROR")

# Nhật ký
first_temp = temp; name, temp, uid = account("b"); weak = "saidinhdang" + uuid.uuid4().hex.translate(str.maketrans("0123456789", "ghijklmnop"))
refused("Mật khẩu mới sai định dạng", first(name, temp, weak), "PARAM_ERROR")
o = subprocess.run(["docker", "logs", "--tail", "4000", DB.replace("-mysql-", "-backend-")], capture_output=True); log = (o.stdout + o.stderr).decode("utf-8", "replace")
check("Log máy chủ không có mật khẩu tạm, mật khẩu mới hay mật khẩu bị từ chối", o.returncode == 0 and bool(log) and not any(p in log for p in (first_temp, temp, own, weak)), f"{len(log.splitlines())} dòng")
finish()
