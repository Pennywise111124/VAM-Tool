"""K13, K14: hai vòng duyệt, góp ý, nghiệm thu và mở lại. Gồm TC-02, TC-04, TC-05, TC-06, TC-07.

Chạy: python kiem_tra_duyet.py <địa chỉ> <container MySQL> <tệp trạng thái của K07> <thư mục đoạn mẫu>
"""
import hashlib, sys, uuid
from concurrent.futures import ThreadPoolExecutor

from chung import P, call, check, expect, finish, good, kf, labels, lock, login, new, new_project, new_task, patch, rev, sql, st, step

WHO = ("quanly", "gan", "duyet1", "duyet2", "quanlyB", "ngoai")
with ThreadPoolExecutor(6) as ex: T = dict(zip(WHO, ex.map(login, WHO)))
U = {k: P[k]["id"] for k in WHO}; M, A, R1, R2 = (T[k] for k in WHO[:4]); team = [U[k] for k in ("gan", "duyet1", "duyet2")]; seq = st["sequence"]
lease = lambda t, tok=A: lock(t, tok, "tab")[1]["data"]["lease_id"]
issues = lambda t, tok=A: good("GET", f"/vam/v1/tasks/{t}/issues", tok=tok)["issues"]
report = lambda t, tok, c=None, **k: call("POST", f"/vam/v1/tasks/{t}/issues", {"task_rev": rev(t), "client_op": c or str(uuid.uuid4()), "frame": 42, "position": {"x": 10, "y": 20}, "body": "Cạnh phải hộp cắt vào thân xe"} | k, tok)
act = lambda t, i, what, tok, c=None, **k: call("POST", f"/vam/v1/issues/{i}/{what}", {"task_rev": rev(t), "client_op": c or str(uuid.uuid4()), "body": "xem lại"} | k, tok)
state = lambda t: sql(f"SELECT state FROM vam_task WHERE id={t};")
events = lambda t: [(e["action"], e["old_state"], e["new_state"], e["actor"]) for e in good("GET", f"/vam/v1/tasks/{t}/events", tok=M)]
submit = lambda t, tok=A, **k: step(t, "submit", tok, lease_id=lease(t, tok), **k)


def run(t):
    """Một lượt TC-04 đầy đủ. Trả True khi mọi bước đúng trạng thái và đúng người nhận."""
    ok = [(r := submit(t))[0] == 200 and r[1]["data"]["assignee"] == U["duyet1"]]
    i1 = report(t, R1)[1]["data"]["issue"]["issue_id"]; r = step(t, "return", R1, reason="sửa"); ok.append(r[1]["data"]["state"] == "rework" and r[1]["data"]["assignee"] == U["gan"])
    ok.append(act(t, i1, "answer", A, lease_id=lease(t))[0] == 200); ok.append(submit(t)[1]["data"]["state"] == "review1")
    ok.append(act(t, i1, "close", R1)[0] == 200); r = step(t, "approve", R1); ok.append(r[1]["data"]["state"] == "review2" and r[1]["data"]["assignee"] == U["duyet2"])
    i2 = report(t, R2)[1]["data"]["issue"]["issue_id"]; r = step(t, "return", R2, reason="sửa"); ok.append(r[1]["data"]["state"] == "rework" and r[1]["data"]["assignee"] == U["gan"])
    ok.append(act(t, i2, "answer", A, lease_id=lease(t))[0] == 200); r = submit(t); ok.append(r[1]["data"]["state"] == "review1" and r[1]["data"]["assignee"] == U["duyet1"])
    ok.append(step(t, "approve", R1)[1]["data"]["state"] == "review2"); ok.append(act(t, i2, "close", R2)[0] == 200)
    r = step(t, "approve", R2); ok.append(r[1]["data"]["state"] == "accepted" and r[1]["data"]["assignee"] is None and len(r[1]["data"]["snapshot"]["digest"]) == 64)
    moves = [(e[2], e[3]) for e in events(t) if e[1] != e[2] and e[1]]
    return all(ok) and moves == [("annotating", U["quanly"]), ("review1", U["gan"]), ("rework", U["duyet1"]), ("review1", U["gan"]), ("review2", U["duyet1"]), ("rework", U["duyet2"]), ("review1", U["gan"]), ("review2", U["duyet1"]), ("accepted", U["duyet2"])]


print("-- Nộp bài và vòng 1 (TC-05, TC-06)")
t = new_task(seq, "box2d", M, team); L = lease(t); patch(t, A, L, [new("a17", "xe-17", [kf(40), kf(42, 100)]), new("a18", "xe-18", [kf(42, 300)])])
for who in ("quanly", "duyet1", "duyet2", "ngoai"): expect(f"{who} không nộp thay được", step(t, "submit", T[who], lease_id=L), 403, "FORBIDDEN")
expect("Nộp khi không có khóa", step(t, "submit", A), 423, "LEASE_INVALID"); expect("Nộp với phiên bản cũ", step(t, "submit", A, v=1, lease_id=L), 409, "STALE_REV")
expect("Người duyệt 1 chưa tới lượt", step(t, "approve", R1), 409, "INVALID_STATE"); expect("Chưa tới lượt thì chưa góp ý được", report(t, R1), 409, "INVALID_STATE")
v = rev(t); r = expect("Nộp bài", step(t, "submit", A, "s1", v, lease_id=L), 200, "OK"); check("Sang vòng 1, đúng người nhận, phiên bản tăng một", (r["state"], r["assignee"], r["task_rev"]) == ("review1", U["duyet1"], v + 1))
check("Nộp xong thì khóa bị thu hồi", sql(f"SELECT COUNT(*) FROM vam_task WHERE id={t} AND lease_id IS NULL;") == "1"); expect("Người gán không sửa được khi đang duyệt", patch(t, A, L, [new("z", "z", [kf(42)])]), 409, "INVALID_STATE")
n = len(events(t)); r2 = step(t, "submit", A, "s1", v, lease_id=L); check("Gửi lại yêu cầu nộp trả kết quả cũ, không thêm sự kiện", r2[0] == 200 and r2[1]["data"] == r and len(events(t)) == n)
expect("Trả bài khi chưa nêu lỗi nào", step(t, "return", R1, reason="x"), 409, "INVALID_STATE")
for who in ("gan", "quanly"): expect(f"{who} không tạo được góp ý", report(t, T[who]), 403, "FORBIDDEN")
expect("Người duyệt 2 chưa tới lượt", report(t, R2), 409, "INVALID_STATE")
expect("Góp ý thiếu vị trí và nhãn", report(t, R1, position=None), 422, "INVALID_LABEL"); expect("Góp ý ngoài khung của việc", report(t, R1, frame=44), 422, "INVALID_LABEL"); expect("Góp ý vào nhãn không tồn tại", report(t, R1, label_id="zz"), 422, "INVALID_LABEL"); expect("Góp ý không có nội dung", report(t, R1, body=" "), 400, "PARAM_ERROR")
r = expect("Góp ý I1 vào a17", report(t, R1, "i1", label_id="a17", position=None), 201, "OK")["issue"]; I1 = r["issue_id"]; check("Góp ý giữ khung, camera, tâm hộp và vòng", r["round"] == 1 and r["state"] == "open" and r["anchor"]["position"] == {"x": 140.0, "y": 110.0} and r["anchor"]["camera"] == "FRONT", r["anchor"])
expect("Vòng 1 chặn khi I1 đang mở", step(t, "approve", R1), 409, "INVALID_STATE"); expect("Trả bài thiếu lý do", step(t, "return", R1), 400, "PARAM_ERROR"); v = rev(t); r = step(t, "return", R1, "r1", v, reason="Hộp quá hẹp"); expect("Trả bài", r, 200, "OK")
check("Gửi lại yêu cầu trả bài không ghi thêm", step(t, "return", R1, "r1", v, reason="Hộp quá hẹp")[1]["data"] == r[1]["data"] and rev(t) == v + 1)
L = lease(t); expect("Chưa trả lời lỗi thì chưa nộp lại được", step(t, "submit", A, lease_id=L), 409, "INVALID_STATE"); b = (rev(t), issues(t)); expect("Người gán không tự đóng lỗi", act(t, I1, "close", A), 403, "FORBIDDEN"); expect("Người duyệt 2 không đóng lỗi vòng 1", act(t, I1, "close", R2), 403, "FORBIDDEN"); check("Trạng thái lỗi và phiên bản giữ nguyên", (rev(t), issues(t)) == b)
expect("Trả lời khi không có khóa", act(t, I1, "answer", A), 423, "LEASE_INVALID"); w = labels(t, A)["a17"]["rev"]; expect("Sửa a17 rộng 84 px", patch(t, A, L, [{"op": "update", "id": "a17", "base_rev": w, "data": {"keyframes": [kf(42, 100, w=84)]}}]), 200); expect("Trả lời I1", act(t, I1, "answer", A, lease_id=L, body="Đã nới hộp"), 200, "OK"); expect("Trả lời lần hai bị từ chối", act(t, I1, "answer", A, lease_id=L), 409, "INVALID_STATE")
expect("Nộp lại", step(t, "submit", A, lease_id=L), 200, "OK"); expect("Vòng 1 chặn khi I1 mới trả lời", step(t, "approve", R1), 409, "INVALID_STATE"); expect("Mở lại lỗi phải có lý do", act(t, I1, "reopen", R1, body=""), 400, "PARAM_ERROR"); expect("Người duyệt đúng vòng mở lại lỗi", act(t, I1, "reopen", R1, body="Vẫn cắt"), 200, "OK"); expect("Đóng I1", act(t, I1, "close", R1, body=None), 200, "OK")
m = [x["body"] for x in issues(t)[0]["messages"]]; check("Giữ đủ các lượt trao đổi", m == ["Cạnh phải hộp cắt vào thân xe", "Đã nới hộp", "Vẫn cắt"], m); check("Góp ý vẫn trỏ đúng a17 sau khi hộp đổi", issues(t)[0]["anchor"]["label_id"] == "a17")
expect("Chuyển vòng 2", step(t, "approve", R1), 200, "OK")

print("-- Vòng 2 và nghiệm thu")
r = expect("Vòng 2 tạo I2 cho vật thiếu nhãn", report(t, R2, body="Thiếu một xe"), 201, "OK")["issue"]; I2 = r["issue_id"]; check("I2 thuộc vòng 2", r["round"] == 2); expect("Người duyệt 1 không đóng lỗi vòng 2", act(t, I2, "close", R1), 403, "FORBIDDEN"); expect("Trả bài từ vòng 2", step(t, "return", R2, reason="Thiếu xe"), 200, "OK")
L = lease(t); expect("Nộp khi I2 còn mở", step(t, "submit", A, lease_id=L), 409, "INVALID_STATE"); act(t, I2, "answer", A, lease_id=L); r = step(t, "submit", A, lease_id=L); check("Nộp lại luôn qua vòng 1", r[1]["data"]["state"] == "review1"); expect("Vòng 1 cho qua khi I2 đã trả lời", step(t, "approve", R1), 200, "OK")
v = rev(t); expect("Chưa đóng I2 thì chưa nghiệm thu được", step(t, "approve", R2), 409, "INVALID_STATE"); check("Chưa có bản nghiệm thu, phiên bản giữ nguyên", rev(t) == v and good("GET", f"/vam/v1/tasks/{t}/snapshots", tok=M) == []); expect("Đóng I2", act(t, I2, "close", R2), 200, "OK")
v = rev(t); before = labels(t, A)
with ThreadPoolExecutor(6) as ex: rs = list(ex.map(lambda i: step(t, "approve", R2, f"accept-{i}", v), range(6)))
check("Sáu lần nhấn nghiệm thu cùng lúc chỉ một lần thành công", sorted(x[0] for x in rs) == [200] + [409] * 5, sorted(x[0] for x in rs)); win = next(i for i in range(6) if rs[i][0] == 200); again = step(t, "approve", R2, f"accept-{win}", v)
snaps = lambda: good("GET", f"/vam/v1/tasks/{t}/snapshots", tok=M); blob = lambda v: call("GET", f"/vam/v1/tasks/{t}/snapshots/{v}", tok=M, plain=True)[1]
check("Gửi lại trả kết quả cũ, chỉ một bản nghiệm thu", again[1]["data"] == rs[win][1]["data"] and len(snaps()) == 1); s1 = snaps()[0]; b1 = blob(s1["rev"]); check("Tệp nghiệm thu khớp băm đã lưu", hashlib.sha256(b1).hexdigest() == s1["digest"] and s1["rev"] == v + 1 and s1["accepted_by"] == U["duyet2"])

print("-- TC-07, bản đã nghiệm thu không sửa được")
w = before["a17"]["rev"]; one = [{"op": "update", "id": "a17", "base_rev": w, "data": {"keyframes": [kf(42, 5)]}}]
expect("Người gán ghi vào việc đã nghiệm thu", patch(t, A, L, one), 423, "TASK_ACCEPTED"); expect("Người gán xin khóa", lock(t, A, "tab"), 423, "TASK_ACCEPTED"); expect("Người gán nộp lại", step(t, "submit", A, lease_id=L), 423, "TASK_ACCEPTED")
for who in ("duyet1", "duyet2", "quanly"): expect(f"{who} ghi nhãn", patch(t, T[who], L, one), 403, "FORBIDDEN")
expect("Không giao lại việc đã nghiệm thu", step(t, "assign", M, annotator=team[0], reviewer1=team[1], reviewer2=team[2], reason="x"), 423, "TASK_ACCEPTED"); expect("Người duyệt không thêm góp ý", report(t, R2), 409, "INVALID_STATE"); expect("Tải tệp lên", call("PUT", f"/vam/v1/tasks/{t}/uploads/x.png", raw=b"x", head={"Content-Type": "image/png", "X-VAM-Lease-Id": L}, tok=A), 423, "TASK_ACCEPTED")
img, c = st["image_data"]["42"], st["classes"][str(st["datasets"]["image"])]; old = lambda tok: [call("POST", "/annotate/data/save", {"datasetId": st["datasets"]["image"], "dataInfos": [{"dataId": img, "objects": [], "dataAnnotations": []}]}, tok), call("POST", "/data/annotate", {"datasetId": st["datasets"]["image"], "dataIds": [img], "operateItemType": "SINGLE_DATA"}, tok), call("POST", f"/data/flow/submit/{img}", tok=tok), call("POST", "/data/deleteBatch", {"datasetId": st["datasets"]["image"], "ids": [img]}, tok)]
for who in ("gan", "duyet1", "duyet2", "quanly"): rs = old(T[who]); check(f"{who} dùng bốn đường ghi gốc đều bị chặn", all(x[0] == 403 for x in rs), [x[0] for x in rs])
check("Nhãn, bản nghiệm thu và băm giữ nguyên", labels(t, A) == before and blob(s1["rev"]) == b1)

print("-- K14, mở lại và duyệt lần hai")
for who in ("gan", "duyet1", "duyet2", "quanlyB"): expect(f"{who} không mở lại được", step(t, "reopen", T[who], reason="x"), 403, "FORBIDDEN")
expect("Mở lại thiếu lý do", step(t, "reopen", M), 400, "PARAM_ERROR"); r = expect("Quản lý mở lại", step(t, "reopen", M, reason="Đổi quy định"), 200, "OK"); check("Về bước cần sửa, giao cho người gán", (r["state"], r["assignee"]) == ("rework", U["gan"])); expect("Mở lại lần nữa", step(t, "reopen", M, reason="x"), 409, "INVALID_STATE")
L = lease(t); expect("Sửa a17 sau khi mở lại", patch(t, A, L, one), 200, "OK"); submit(t); step(t, "approve", R1); expect("Nghiệm thu lần hai", step(t, "approve", R2), 200, "OK"); s = snaps(); check("Có hai bản nghiệm thu, băm khác nhau", len(s) == 2 and s[0] == s1 and s[1]["digest"] != s1["digest"], [x["rev"] for x in s])
check("Bản cũ còn nguyên từng byte", blob(s1["rev"]) == b1 and hashlib.sha256(b1).hexdigest() == s1["digest"]); check("Lịch sử có lý do mở lại", ("reopen", "accepted", "rework", U["quanly"]) in events(t)); expect("Người ngoài không đọc bản nghiệm thu", call("GET", f"/vam/v1/tasks/{t}/snapshots", tok=T["ngoai"]), 403, "FORBIDDEN")

print("-- Một người không duyệt cả hai vòng")
role = lambda who, name, on: good("POST", f"/vam/v1/projects/{st['project_a']}/members", {"user_id": U[who], "role": name, "active": on}, M)
extra = (("ngoai", "review1"), ("duyet1", "review2")); swap = {"annotator": U["gan"], "reviewer1": U["ngoai"], "reviewer2": U["duyet1"], "reason": "đổi người"}
for who, name in extra: role(who, name, True)
t = new_task(seq, "box2d", M, team); submit(t); step(t, "approve", R1); v = rev(t)
expect("Người đã duyệt vòng 1 không được giao vòng 2", step(t, "assign", M, **swap), 409, "INVALID_STATE"); check("Người và phiên bản giữ nguyên", rev(t) == v and state(t) == "review2")
sql(f"UPDATE vam_assignment SET user_id={U['ngoai']} WHERE task_id={t} AND role='review1' AND is_current=1; UPDATE vam_assignment SET user_id={U['duyet1']} WHERE task_id={t} AND role='review2' AND is_current=1;")
expect("Dữ liệu cũ đã giao như vậy cũng không nghiệm thu được", step(t, "approve", R1), 409, "INVALID_STATE")
t = new_task(seq, "box2d", M, team); submit(t); step(t, "approve", R1); report(t, R2); step(t, "return", R2, reason="sửa"); expect("Đang sửa lại thì đổi chỗ hai người duyệt được", step(t, "assign", M, **swap), 200, "OK")
act(t, issues(t)[0]["issue_id"], "answer", A, lease_id=lease(t)); submit(t); expect("Người khác duyệt vòng 1", step(t, "approve", T["ngoai"]), 200, "OK"); act(t, issues(t)[0]["issue_id"], "close", R1); r = expect("Lượt mới có hai người khác nhau nên nghiệm thu được", step(t, "approve", R1), 200, "OK"); check("Đã nghiệm thu", state(t) == "accepted")
for who, name in extra: role(who, name, False)

print("-- Người duyệt bị thu vai")
for who, name in (("duyet1", "review1"), ("duyet2", "review2")):
    t = new_task(seq, "box2d", M, team); role(who, name, False)
    try: expect(f"{who} mất vai thì chưa nộp được", submit(t), 409, "INVALID_STATE"); check("Việc vẫn ở người gán", state(t) == "annotating")
    finally: role(who, name, True)
    expect("Có vai lại thì nộp được", submit(t), 200, "OK")
role("duyet2", "review2", False)
try: expect("Người duyệt 2 mất vai sau khi nộp thì vòng 1 chưa chuyển tiếp", step(t, "approve", R1), 409, "INVALID_STATE"); check("Việc vẫn ở vòng 1", state(t) == "review1")
finally: role("duyet2", "review2", True)
expect("Có vai lại thì chuyển được", step(t, "approve", R1), 200, "OK")

print("-- TC-04, 20 việc đủ năm loại")
# Một đoạn chỉ có một việc bản đồ, kể cả việc đã hủy. Chạy lại bài này thì dùng việc hộp thay cho việc bản đồ.
has_map = sql(f"SELECT COUNT(*) FROM vam_task WHERE sequence_id={seq} AND kind='lane';") != "0"
kinds = ["box2d", "mask2d", "box3d", "points3d"] * 4 + ["box3d" if has_map else "lane", "box2d", "mask2d", "points3d"]
with ThreadPoolExecutor(4) as ex: ok = sum(ex.map(lambda k: run(new_task(seq, k, M, team)), kinds))
check("Mỗi việc đi đúng bước và đúng người ở mọi lượt", ok == 20, f"{ok}/20")

print("-- TC-02, hai dự án")
B, sB = new_project(T["quanlyB"], "Dự án B", sys.argv[4]); mb = lambda who, role, active=True: good("POST", f"/vam/v1/projects/{B}/members", {"user_id": U[who], "role": role, "active": active}, T["quanlyB"])
mb("ngoai", "annotator"); mb("quanlyB", "review1"); mb("duyet2", "review2"); tb = new_task(sB, "box2d", T["quanlyB"], [U["ngoai"], U["quanlyB"], U["duyet2"]]); mb("duyet2", "review2", False); N = T["ngoai"]; patch(tb, N, lease(tb, N), [new("b1", "xe-1", [kf(42)])]); b = (rev(tb), labels(tb, T["quanlyB"]))
for who in ("quanly", "gan", "duyet1", "duyet2"): rs = [patch(tb, T[who], None, [new("x", "x", [kf(42)])]), step(tb, "submit", T[who]), step(tb, "approve", T[who]), report(tb, T[who]), step(tb, "reopen", T[who], reason="x")]; check(f"{who} của A không ghi được vào B", all(x[0] == 403 for x in rs), [x[0] for x in rs])
check("Việc của B giữ nguyên", (rev(tb), labels(tb, T["quanlyB"])) == b); mb("duyet2", "review2"); mb("gan", "review1"); expect("Người gán ở A thành duyệt 1 ở B", step(tb, "assign", T["quanlyB"], annotator=U["ngoai"], reviewer1=U["gan"], reviewer2=U["duyet2"], reason="đổi người"), 200, "OK"); submit(tb, N)
expect("Tạo được góp ý ở B", report(tb, A), 201, "OK"); expect("Không sửa được nhãn ở B", patch(tb, A, None, [new("x", "x", [kf(42)])]), 403, "FORBIDDEN"); ta = new_task(seq, "box2d", M, team); expect("Vẫn gán được ở A khi giữ khóa", patch(ta, A, lease(ta), [new("a1", "xe-1", [kf(42)])]), 200, "OK")
f = good("GET", f"/vam/v1/tasks/{tb}", tok=A)["frames"][0]["assets"][0]["file_key"]; link = f"/vam/v1/sequences/{sB}/files/{f}"; check("Đọc được tệp khi còn quyền", call("GET", link, tok=A, plain=True)[0] == 200); mb("gan", "review1", False); expect("Thu quyền xong, link cũ không trả tệp", call("GET", link, tok=A), 403, "FORBIDDEN"); expect("Thu quyền xong, không góp ý được nữa", report(tb, A), 403, "FORBIDDEN")
finish()
