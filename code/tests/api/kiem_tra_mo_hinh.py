"""Chạy mô hình tự động qua luồng của Xtreme1 với dịch vụ thử trong code/vam/model-thu.

Chạy: python kiem_tra_mo_hinh.py <địa chỉ> <container MySQL> <tệp trạng thái> <thư mục dữ liệu> <container model-thu>
Thư mục có anh.zip (ảnh thật có xe), lidar.zip (đoạn mẫu của tao_doan_mau.py), dap-an.json tùy chọn {"tên ảnh": [[x1,y1,x2,y2]]}.
Phần ảnh là mô hình thật chạy CPU. Phần LiDAR là dịch vụ GIẢ, chỉ chứng minh dữ liệu đi đúng đường.
"""
import os
from chung import *

D, SERVICE = sys.argv[4:6]; M, run = login("quanly"), uuid.uuid4().hex[:6]; docker = lambda *a: subprocess.run(["docker", *a], check=True, capture_output=True)
rows = lambda q: [json.loads(x) for x in sql(q).replace("\\\\", "\\").split("\n") if x]


def upload(kind, name):
    ds = good("POST", "/dataset/create", {"name": f"k07-mohinh-{name}-{run}", "type": kind}, M)["id"]; pre = good("GET", f"/data/generatePresignedUrl?fileName={name}.zip&datasetId={ds}", tok=M)
    with op.open(urllib.request.Request(pre["presignedUrl"], data=open(f"{D}/{name}.zip", "rb").read(), method="PUT"), timeout=60) as r: assert r.status == 200
    ser = good("POST", "/data/upload", {"fileUrl": pre["accessUrl"], "datasetId": ds, "source": "LOCAL", "dataFormat": "XTREME1"}, M)
    for _ in range(60):
        r = good("GET", f"/data/findUploadRecordBySerialNumbers?serialNumbers={ser}", tok=M)
        if r and r[0]["status"] in ("PARSE_COMPLETED", "FAILED"): break
        time.sleep(1)
    return ds, {i["id"]: i["name"] for i in good("GET", f"/data/findByPage?pageNo=1&pageSize=100&datasetId={ds}", tok=M)["list"]}


record = lambda ds: next(iter(good("GET", f"/modelRun/findModelRunRecordByPage?pageNo=1&pageSize=5&datasetIds={ds}", tok=M)["list"]), None)
start = lambda ds, model, classes: call("POST", "/model/modelRun", {"datasetId": ds, "modelId": model, "resultFilterParam": {"minConfidence": .3, "maxConfidence": 1, "classes": classes}, "dataFilterParam": {"dataCountRatio": 100, "isExcludeModelData": False}}, M)


def wait(ds, limit=60):
    """Lượt chạy mới nhất của dataset, khi đã kết thúc."""
    for _ in range(limit * 2):
        r = sql(f"SELECT id,status,data_count FROM model_run_record WHERE dataset_id={ds} AND is_deleted=0 ORDER BY id DESC LIMIT 1;").split("\t")
        if len(r) == 3 and r[1] in ("SUCCESS", "FAILURE", "SUCCESS_WITH_ERROR"): return int(r[0]), r[1], int(r[2])
        time.sleep(.5)
    return None, "TIMEOUT", 0


found = lambda ds, run_id: [(int(a), json.loads(b)) for a, b in (x.split("\t", 1) for x in sql(f"SELECT data_id,class_attributes FROM data_annotation_object WHERE dataset_id={ds} AND source_type='MODEL' AND source_id={run_id};").split("\n") if x)]
with ThreadPoolExecutor(2) as ex: (img, images), (fus, scenes) = ex.map(lambda a: upload(*a), (("IMAGE", "anh"), ("LIDAR_FUSION", "lidar")))

print("-- Ảnh, mô hình thật trên CPU"); t = time.time(); expect("Bắt đầu lượt chạy", start(img, 2, ["car", "truck", "bus"]), 200, "OK"); rid, status, n = wait(img); check("Lượt chạy thành công trên mọi ảnh", status == "SUCCESS" and n == len(images), f"{status}, {n} ảnh, {time.time() - t:.0f} giây")
got = found(img, rid); check("Có hộp gợi ý trong cơ sở dữ liệu, đủ tọa độ, điểm tin cậy và lớp", got and all(o["type"] == "RECTANGLE" and len(o["points"]) == 2 and .3 <= float(o["confidence"]) <= 1 and o["modelClass"].lower() in ("car", "truck", "bus") for _, o in got), f"{len(got)} hộp")
if os.path.exists(f"{D}/dap-an.json"):
    def iou(a, b): w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1]); i = max(w, 0) * max(h, 0); s = lambda q: (q[2] - q[0]) * (q[3] - q[1]); return i / (s(a) + s(b) - i)
    truth = json.load(open(f"{D}/dap-an.json")); hit = wrong = big = big_hit = 0
    for d, name in images.items():
        boxes = [[float(o["points"][k][c]) for k in (0, 1) for c in "xy"] for i, o in got if i == d]; used = set()
        for want in truth.get(name, []):
            best = max(((iou(want, b), j) for j, b in enumerate(boxes) if j not in used), default=(0, -1)); ok = best[0] >= .5; hit += ok; used |= {best[1]} if ok else set()
            if (want[2] - want[0]) * (want[3] - want[1]) >= 96 * 96: big += 1; big_hit += ok
        wrong += len(boxes) - len(used)
    total_truth = sum(map(len, truth.values())); print(f"       so với hộp Waymo ở IoU 0,5: trúng {hit}/{total_truth} xe, riêng xe lớn từ 96×96 px trúng {big_hit}/{big}, {wrong} hộp thừa"); check("Tọa độ đúng tỷ lệ ảnh gốc: trúng quá nửa số xe lớn", big_hit * 2 > big)

print("-- LiDAR, dịch vụ GIẢ"); expect("Bắt đầu lượt chạy", start(fus, 1, ["CAR", "PEDESTRIAN"]), 200, "OK"); rid3, status, n = wait(fus); got = found(fus, rid3); check("Lượt chạy thành công, mỗi cảnh nhận đúng hai hộp cố định", status == "SUCCESS" and len(got) == 2 * len(scenes), f"{status}, {n} cảnh, {len(got)} hộp")
check("Tâm, cỡ và góc giữ nguyên qua Xtreme1", {(float(o["center3D"]["x"]), float(o["size3D"]["x"]), float(o["rotation3D"]["z"])) for _, o in got} == {(12.0, 4.4, .1), (8.0, .6, 0.0)} if got else False)

print("-- Lỗi, chạy lại và xóa"); docker("stop", "-t", "1", SERVICE)
try: start(fus, 1, ["CAR"]); bad, status, _ = wait(fus, 90); check("Dịch vụ tắt thì lượt chạy báo thất bại", bad != rid3 and status == "FAILURE", status)
finally: docker("start", SERVICE); time.sleep(12)  # Java nhớ tên máy không tìm thấy trong 10 giây
expect("Chạy lại lượt thất bại", call("POST", "/model/reRun", {"id": bad}, M), 200, "OK"); time.sleep(1); again, status, _ = wait(fus); check("Chạy lại thành công", again == bad and status == "SUCCESS" and len(found(fus, bad)) == len(scenes), status)
expect("Xóa lượt chạy", call("POST", f"/modelRun/delete/{bad}", {}, M), 200, "OK"); time.sleep(2); left_over = lambda r: int(sql(f"SELECT COUNT(*) FROM model_dataset_result WHERE run_record_id={r};"))
check("Bảng kết quả của lượt đã xóa không còn, lượt khác giữ nguyên", left_over(bad) == 0 and left_over(rid3) == len(scenes) and len(found(fus, rid3)) == 2 * len(scenes)); print(f"       Xtreme1 gốc giữ lại {len(found(fus, bad))} hộp gợi ý của lượt đã xóa")

print("-- Dữ liệu thuộc dự án VAM"); bound = st["datasets"]; before = sql("SELECT COUNT(*) FROM model_run_record;")
for name, ds, model, classes in (("ảnh", bound["image"], 2, ["car"]), ("LiDAR", bound["fusion"], 1, ["CAR"])): expect(f"Không chạy mô hình ghi thẳng vào dataset {name} đã gắn", start(ds, model, classes), 403, "FORBIDDEN")
check("Không sinh lượt chạy nào", sql("SELECT COUNT(*) FROM model_run_record;") == before)
finish()
