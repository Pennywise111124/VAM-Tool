"""FR-34, TC-39: thời gian trung vị theo nguồn của các việc đã nghiệm thu.

Chạy: python kiem_tra_thoi_gian.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu>
Nguồn nội suy do máy chủ tính, không có thời gian thao tác nên không nằm trong báo cáo.
"""
import io, sys, uuid
from statistics import median

from PIL import Image

from chung import P, call, check, expect, finish, good, kf, lock, login, new, new_project, new_task, patch, rev, sql, step

M, A, R1, R2, OUT = (login(k) for k in ("quanly", "gan", "duyet1", "duyet2", "ngoai"))
team = [P[k]["id"] for k in ("gan", "duyet1", "duyet2")]
pid, seq = new_project(M, "thoi-gian", sys.argv[4])
for u, r in zip(team, ("annotator", "review1", "review2")): good("POST", f"/vam/v1/projects/{pid}/members", {"user_id": u, "role": r}, M)
lease = lambda t: lock(t, A, "tab")[1]["data"]["lease_id"]
stats = lambda tok=M: call("GET", f"/vam/v1/projects/{pid}/stats", tok=tok)


def accept(t): [step(t, "submit", A, lease_id=lease(t)), step(t, "approve", R1), step(t, "approve", R2)]


def label(i, n, source, ms):
    o = new(i, i, [kf(40, 20 + n * 30)], source=source)
    if source != "manual": o["model_version"] = "thu-1"
    return o if ms is None else o | {"active_ms": ms}


def edit(i, ms, x, base=1): return {"op": "update", "base_rev": base, "id": i, "data": {"keyframes": [kf(40, x)]}} | ({} if ms is None else {"active_ms": ms})


def mask(t, L, i, x, source, ms, track="xe-1", camera="FRONT"):
    im = Image.new("L", (640, 400)); im.paste(255, (x, 80, x + 30, 120)); b = io.BytesIO(); im.save(b, "PNG")
    up = call("PUT", f"/vam/v1/tasks/{t}/uploads/{i}.png", raw=b.getvalue(), head={"Content-Type": "image/png", "X-VAM-Lease-Id": L}, tok=A)[1]["data"]["upload_id"]
    o = {"op": "create", "base_rev": 0, "id": i, "kind": "mask2d", "frame": 40, "class": "vehicle", "track": track, "source": source, "active_ms": ms, "data": {"camera": camera, "upload_id": up, "width": 640, "height": 400}}
    return o | ({} if source == "manual" else {"model_version": "thu-1"})


print("-- Nhãn có thời gian đã biết")
t = new_task(seq, "box2d", M, team); L = lease(t)
made = {"tay": ("manual", (2000, 6000, 4000)), "may": ("ai", (500, 700, 900)), "sua": ("ai", (1000, 1000, 1000))}
ops = [label(f"{k}{i}", n * 3 + i, src, ms) for n, (k, (src, times)) in enumerate(made.items()) for i, ms in enumerate(times)]
op = str(uuid.uuid4()); v = rev(t)
expect("Lưu chín nhãn", patch(t, A, L, ops, op, v), 200, "OK")
expect("Gửi lại cùng lệnh", patch(t, A, L, ops, op, v), 200, "OK")
expect("Sửa ba nhãn AI", patch(t, A, L, [edit(f"sua{i}", ms, 300 + i * 30) for i, ms in enumerate((1500, 2500, 9000))]), 200, "OK")
expect("Thêm nhãn chưa đo và nhãn sẽ xóa", patch(t, A, L, [label("chuado", 9, "manual", None), label("bo", 10, "manual", 8000), label("dodang", 11, "manual", 100)]), 200, "OK")
expect("Xóa một nhãn, sửa một nhãn mà không đo", patch(t, A, L, [{"op": "delete", "scope": "track", "id": "bo", "base_rev": 1}, edit("dodang", None, 400)]), 200, "OK")

print("-- Mặt nạ tô lại thành nhãn mới")
tm = new_task(seq, "mask2d", M, team); L = lease(tm)
expect("Tô mặt nạ AI", patch(tm, A, L, [mask(tm, L, "m1", 60, "ai", 3000)]), 200, "OK")
expect("Tô lại bằng tay", patch(tm, A, L, [{"op": "delete", "scope": "object", "id": "m1", "base_rev": 1}, mask(tm, L, "m2", 70, "manual", 1000)]), 200, "OK")
sql(f"INSERT INTO vam_frame_asset (sequence_id, idx, sensor_key, binding_id, data_id, asset_key, file_id) SELECT sequence_id, idx, 'SIDE_LEFT', binding_id, data_id, asset_key, file_id FROM vam_frame_asset WHERE sequence_id={seq} AND sensor_key='FRONT' AND asset_key='image';")
expect("Cùng vật, cùng khung ở camera khác", patch(tm, A, L, [mask(tm, L, "m3", 70, "manual", 600, camera="SIDE_LEFT")]), 200, "OK")
expect("Vẽ một mặt nạ khác", patch(tm, A, L, [mask(tm, L, "m4", 200, "manual", 2000, "xe-2")]), 200, "OK")
expect("Xóa và lưu", patch(tm, A, L, [{"op": "delete", "scope": "object", "id": "m4", "base_rev": 1}]), 200, "OK")
expect("Lần lưu sau mới vẽ lại", patch(tm, A, L, [mask(tm, L, "m5", 200, "manual", 500, "xe-2")]), 200, "OK")

print("-- Quyền và phạm vi")
before = expect("Quản lý đọc được", stats(), 200, "OK")
check("Việc chưa nghiệm thu không tính", before["groups"] == [] and before["discarded"]["labels"] == 0, before)
for n, tok in (("Người gán", A), ("Người duyệt", R1), ("Người ngoài dự án", OUT)): expect(f"{n} bị từ chối", stats(tok), 403)
accept(t); accept(tm)
d = expect("Đọc sau khi nghiệm thu", stats(), 200, "OK"); g = {(x["kind"], x["source"]): x for x in d["groups"]}
check("Đủ số việc theo trạng thái", d["tasks"] == {"accepted": 2}, d["tasks"])

print("-- Đối chiếu")
one = lambda kind, src, labels, times: {"kind": kind, "source": src, "labels": labels, "measured": len(times), "median_ms": median(times), "total_ms": sum(times)}
check("Vẽ tay: trung vị 4 giây, hai nhãn chưa đo đủ để riêng", g["box2d", "manual"] == one("box2d", "manual", 5, [2000, 6000, 4000]), g["box2d", "manual"])
check("AI nhận nguyên dạng", g["box2d", "ai"] == one("box2d", "ai", 3, [500, 700, 900]), g["box2d", "ai"])
check("AI đã sửa: cộng cả lần nhận và lần sửa, gửi lại không tính hai lần", g["box2d", "ai_edited"] == one("box2d", "ai_edited", 3, [2500, 3500, 10000]), g["box2d", "ai_edited"])
check("Mặt nạ tô lại giữ thời gian cũ, camera khác và lần vẽ lại sau đó tính riêng", g["mask2d", "manual"] == one("mask2d", "manual", 3, [4000, 600, 500]) and ("mask2d", "ai") not in g, g["mask2d", "manual"])
check("Công đã bỏ để riêng", d["discarded"] == {"labels": 2, "unmeasured": 0, "total_ms": 10000}, d["discarded"])
raw = int(sql(f"SELECT SUM(el.active_ms) FROM vam_event_label el JOIN vam_event e ON e.id=el.event_id WHERE e.task_id IN ({t},{tm});"))
check("Tổng khớp sự kiện thô, trừ nhãn đo thiếu", raw == sum(x["total_ms"] or 0 for x in d["groups"]) + d["discarded"]["total_ms"] + 100, raw)
expect("Mở lại việc thì nhãn rời khỏi số đo", step(tm, "reopen", M, reason="bài thử"), 200, "OK")
check("Chỉ còn việc đang nghiệm thu", {x["kind"] for x in stats()[1]["data"]["groups"]} == {"box2d"})
finish()
