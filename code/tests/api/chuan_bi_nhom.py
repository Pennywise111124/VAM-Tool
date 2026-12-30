"""Tạo dự án, tài khoản và nhiệm vụ cho buổi kiểm tra của nhóm, dùng đoạn giả lập 40-43.

Chạy: python chuan_bi_nhom.py <địa chỉ> <container MySQL> <tệp trạng thái> <thư mục đoạn mẫu> <địa chỉ thành viên sẽ mở> <tệp ra, ngoài repo> [<số người gán, mặc định 5>]
Cần chạy kiem_tra_du_an.py trước để có tệp trạng thái. Tệp ra có mật khẩu, gửi riêng cho từng người rồi xóa.
"""
import pathlib
from chung import *

D, OPEN, OUT = sys.argv[4], sys.argv[5].rstrip("/"), pathlib.Path(sys.argv[6]).resolve(); N = int(sys.argv[7]) if len(sys.argv) > 7 else 5
if pathlib.Path(__file__).resolve().parents[3] in OUT.parents: sys.exit("Tệp ra có mật khẩu, hãy đặt ngoài repo")
run = uuid.uuid4().hex[:4]


boss = person(f"quanly_{run}"); project, sequence = new_project(boss["token"], "Kiểm tra nhóm", D)
crew = {n: person(f"{n}_{run}") for n in [f"gan{i + 1}" for i in range(N)] + ["duyet1", "duyet2"]}
for n, u in crew.items(): good("POST", f"/vam/v1/projects/{project}/members", {"user_id": u["id"], "role": {"duyet1": "review1", "duyet2": "review2"}.get(n, "annotator")}, boss["token"])
rows = [f"Địa chỉ: {OPEN}. Dự án {project}, bản thử {run}.", "", "| Người | Tài khoản | Mật khẩu | Việc | Đường mở |", "|---|---|---|---|---|"]; first = None
for i in range(N):
    u = crew[f"gan{i + 1}"]; kind = "box3d" if i % 2 else "box2d"; t = new_task(sequence, kind, boss["token"], (u["id"], crew["duyet1"]["id"], crew["duyet2"]["id"])); first = first or t
    rows.append(f"| gan{i + 1} | {u['username']} | {u['password']} | {t}, {'hộp LiDAR' if i % 2 else 'hộp ảnh'} | {OPEN}/tool/{'pc' if i % 2 else 'image'}?vamTaskId={t} |")
for n in ("duyet1", "duyet2"): rows.append(f"| {n} | {crew[n]['username']} | {crew[n]['password']} | {first}, duyệt | {OPEN}/tool/image?vamTaskId={first} |")
rows.append(f"| quanly | {boss['username']} | {boss['password']} | quản lý | {OPEN} |")
OUT.write_text("\n".join(rows) + "\n", encoding="utf-8"); print(f"Đã tạo {N} việc cho {N} người gán, dự án {project}. Tài khoản nằm ở {OUT}")
