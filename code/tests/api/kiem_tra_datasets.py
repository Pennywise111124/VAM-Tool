"""Mở dữ liệu từ Datasets vào trình vẽ VAM.

Chạy: python kiem_tra_datasets.py <địa chỉ> <container MySQL> <tệp trạng thái> <thư mục đoạn mẫu>
"""
import io
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from chung import *


D = Path(sys.argv[4])
run = uuid.uuid4().hex[:10]
ban = "datasets-page"
ten_bo = {}
bo_thu = set()
du_an_thu = set()
viec_thu = set()


def nguoi(ten):
    u = person(f"ds-{ten}-{run}")
    return u["id"], u["token"]


def so(q):
    return int(sql(q))


def dong(q):
    s = sql(q)
    return [x.split("\t") for x in s.splitlines()] if s else []


def tap_so(q):
    return {int(x[0]) for x in dong(q)}


def duong(p, **q):
    return p + ("?" + urllib.parse.urlencode(q) if q else "")


def doc(p, tok, **q):
    return call("GET", duong(p, **q), tok=tok)


def tao_bo(loai, ten):
    name = f"ds-{ten}-{run}"
    ds = good("POST", "/dataset/create", {"name": name, "type": loai}, U)["id"]
    ds = int(ds)
    ten_bo[ds] = name
    bo_thu.add(ds)
    return ds


def zip_nho(tep):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for p, data in tep.items():
            z.writestr(p, data)
    return b.getvalue()


def lay_mau(tep, duoi):
    with zipfile.ZipFile(D / tep) as z:
        return {
            int(Path(p).stem): z.read(p)
            for p in z.namelist()
            if p.lower().endswith(duoi)
        }


anh_mau = lay_mau("seg-s01-front.zip", ".jpg")
may_mau = lay_mau("seg-s01-fusion.zip", ".pcd")


def zip_anh(so_anh, thu_muc=""):
    dau = thu_muc.strip("/")
    dau = dau + "/" if dau else ""
    return zip_nho({
        f"{dau}image_0/{n}.jpg": anh_mau[40 + i % 4]
        for i, n in enumerate(so_anh)
    })


def zip_may():
    return zip_nho({
        f"lidar_point_cloud_0/{n}.pcd": b
        for n, b in may_mau.items()
    })


def nap(ds, noi_dung, ten):
    assert ds in bo_thu
    tep = f"ds-{ten}-{uuid.uuid4().hex[:8]}.zip"
    pre = good("GET", duong("/data/generatePresignedUrl",
                            fileName=tep, datasetId=ds), tok=U)
    req = urllib.request.Request(
        pre["presignedUrl"], data=noi_dung, method="PUT"
    )
    with op.open(req, timeout=45) as r:
        check(f"{ten}: tải ZIP lên kho", r.status == 200, r.status)

    ser = good("POST", "/data/upload", {
        "fileUrl": pre["accessUrl"],
        "datasetId": ds,
        "source": "LOCAL",
        "dataFormat": "XTREME1",
    }, U)

    han = time.monotonic() + 90
    rec = {}
    while time.monotonic() < han:
        rows = good("GET", duong("/data/findUploadRecordBySerialNumbers",
                                 serialNumbers=ser), tok=U)
        rec = rows[0] if rows else {}
        if rec.get("status") in ("PARSE_COMPLETED", "FAILED"):
            break
        time.sleep(1)

    xong = rec.get("status") == "PARSE_COMPLETED"
    check(f"{ten}: máy chủ đọc xong ZIP", xong, rec.get("status"))
    if not xong:
        raise RuntimeError(f"Không nạp được bộ thử {ds}")


def du_lieu(ds, cha=None):
    assert ds in bo_thu
    loc = "" if cha is None else f" AND parent_id={int(cha)}"
    return {
        int(Path(name).stem): int(i)
        for i, name in dong(
            f"SELECT id,name FROM `data` WHERE dataset_id={ds} "
            f"AND is_deleted=0 AND type='SINGLE_DATA'{loc} ORDER BY id;"
        )
    }


def bo_anh(ten, cac_anh=(40, 41, 42, 43)):
    ds = tao_bo("IMAGE", ten)
    nap(ds, zip_anh(cac_anh), ten)
    ids = du_lieu(ds)
    check(f"{ten}: đủ ảnh đã nạp", set(ids) == set(cac_anh), sorted(ids))
    return ds, ids


def mo(ds, tok, kind="box2d", data=None):
    assert ds in bo_thu
    return call("POST", f"/vam/v1/datasets/{ds}/open",
                {"kind": kind, "data_id": data}, tok)


def mo_thieu(ds, tok):
    assert ds in bo_thu
    return call("POST", f"/vam/v1/datasets/{ds}/open", {}, tok)


def nhan(ten, r, ds, kind, data=None):
    d = expect(ten, r, 200, "OK")
    dung = (
        isinstance(d, dict)
        and {"task_id", "kind", "project_id", "frame"} <= set(d)
        and d.get("kind") == kind
        and all(type(d.get(k)) is int for k in ("task_id", "project_id", "frame"))
    )
    check(f"{ten}: đủ mã việc, loại, dự án và khung", dung)
    if not dung:
        raise RuntimeError(f"Thiếu kết quả mở bộ thử {ds}")

    t, p = d["task_id"], d["project_id"]
    dung_bo = so(
        f"SELECT COUNT(*) FROM vam_task t "
        f"JOIN vam_sequence s ON s.id=t.sequence_id "
        f"JOIN vam_dataset_binding b ON b.project_id=s.project_id "
        f"WHERE t.id={t} AND s.project_id={p} AND b.dataset_id={ds};"
    ) == 1
    check(f"{ten}: việc thuộc đúng bộ thử", dung_bo)
    if not dung_bo:
        raise RuntimeError("Không thao tác trên việc ngoài bộ thử")

    du_an_thu.add(p)
    viec_thu.add(t)
    s = doan(t)
    if data is None:
        frame = so(f"SELECT MIN(idx) FROM vam_frame WHERE sequence_id={s};")
    else:
        rows = dong(
            f"SELECT DISTINCT idx FROM vam_frame_asset "
            f"WHERE sequence_id={s} AND data_id={int(data)};"
        )
        frame = int(rows[0][0]) if len(rows) == 1 else None
    check(f"{ten}: đúng khung", d["frame"] == frame,
          f"nhận {d['frame']}, cần {frame}")
    return d


def doan(t):
    return so(f"SELECT sequence_id FROM vam_task WHERE id={int(t)};")


def cac_doan(p):
    return tap_so(f"SELECT id FROM vam_sequence WHERE project_id={int(p)};")


def anh_doan(s):
    return tap_so(
        f"SELECT DISTINCT data_id FROM vam_frame_asset "
        f"WHERE sequence_id={int(s)};"
    )


def lien_ket(ds):
    return dong(
        f"SELECT project_id,source_version FROM vam_dataset_binding "
        f"WHERE dataset_id={int(ds)};"
    )


def so_du_an(ds):
    # Bắt cả dự án tạo thừa mà chưa gắn được bộ.
    assert ds in bo_thu
    return so(
        f"SELECT COUNT(*) FROM vam_project "
        f"WHERE name='{ten_bo[ds]}';"
    )


def so_viec(s, kind, uid=None):
    assert kind in ("box2d", "mask2d", "box3d")
    loc = "" if uid is None else f" AND a.user_id={int(uid)}"
    return so(
        f"SELECT COUNT(DISTINCT t.id) FROM vam_task t "
        f"JOIN vam_assignment a ON a.task_id=t.id "
        f"AND a.role='annotator' AND a.is_current=1 "
        f"WHERE t.sequence_id={int(s)} AND t.kind='{kind}'{loc};"
    )


def vai(p, role):
    assert role in ("annotator", "manager", "review1", "review2")
    return tap_so(
        f"SELECT user_id FROM vam_member WHERE project_id={int(p)} "
        f"AND role='{role}' AND active=1;"
    )


def thanh_vien(p, uid, role, active=True):
    assert p in du_an_thu
    return call("POST", f"/vam/v1/projects/{p}/members", {
        "user_id": uid, "role": role, "active": active,
    }, U)


def xem_viec(t, tok):
    return good("GET", f"/vam/v1/tasks/{t}", tok=tok)


def viec_moi(ten, d, uid, tok):
    t = d["task_id"]
    x = xem_viec(t, tok)
    check(f"{ten}: đang gán và giao đúng người",
          x["state"] == "annotating" and x["permission"]["can_edit"], x["state"])
    people = x.get("people") or {}
    check(f"{ten}: chỉ có người gán",
          set(people) == {"annotator"}
          and people["annotator"]["user_id"] == uid,
          sorted(people))
    check(f"{ten}: đúng một giao việc hiện hành",
          so(f"SELECT COUNT(*) FROM vam_assignment "
             f"WHERE task_id={t} AND is_current=1;") == 1)


def cung_luc(*viec):
    hen = threading.Barrier(len(viec))

    def lam(fn):
        hen.wait(timeout=15)
        return fn()

    with ThreadPoolExecutor(len(viec)) as ex:
        return list(ex.map(lam, viec))


def co_trong_ds(ds, tok):
    page = good("GET", duong("/dataset/findByPage",
                             pageNo=1, pageSize=100,
                             name=ten_bo[ds]), tok=tok)
    return any(int(x["id"]) == ds for x in page["list"])


def co_theo_loai(ds, tok):
    rows = good("GET", "/dataset/findByType?datasetTypes=IMAGE", tok=tok)
    return any(int(x["id"]) == ds for x in rows)


def trang(ds, tok):
    return doc("/data/findByPage", tok, pageNo=1,
               pageSize=100, datasetId=ds)


def luu_goc(ds, i, tok):
    return call("POST", "/annotate/data/save", {
        "datasetId": ds,
        "dataInfos": [{"dataId": i, "objects": [], "dataAnnotations": []}],
    }, tok)


def khoa_goc(ds, i, tok):
    return call("POST", "/data/annotate", {
        "datasetId": ds,
        "dataIds": [i],
        "operateItemType": "SINGLE_DATA",
    }, tok)


def chan_goc(ds, i, tok, ten):
    expect(f"{ten}: chặn lưu nhãn gốc", luu_goc(ds, i, tok), 403)
    expect(f"{ten}: chặn khóa sửa gốc", khoa_goc(ds, i, tok), 403)
    expect(f"{ten}: chặn nộp gốc",
           call("POST", f"/data/flow/submit/{i}", tok=tok), 403)

    model = {
        "datasetId": ds,
        "dataIds": [i],
        "modelCode": "IMAGE_DETECTION",
        "modelId": mid,
        "resultFilterParam": {
            "minConfidence": 0.5,
            "maxConfidence": 1,
            "classes": ["CAR"],
        },
    }
    for path in ("modelAnnotate", "annotateWithModel"):
        expect(f"{ten}: chặn {path}",
               call("POST", f"/data/{path}", model, tok), 403)
    expect(f"{ten}: chặn nhận diện ảnh",
           call("POST", "/model/image/recognition",
                {"dataId": i, "classes": ["CAR"]}, tok), 403)


def tao_lop(ds):
    assert ds in bo_thu
    good("POST", "/datasetClass/create", {
        "datasetId": ds,
        "name": "vehicle",
        "color": "#f39c12",
        "toolType": "BOUNDING_BOX",
        "toolTypeOptions": {},
        "attributes": [],
    }, U)
    rows = good("GET", f"/datasetClass/findAll/{ds}", tok=U)
    return int(next(x["id"] for x in rows if x["name"] == "vehicle"))


def lop_xe(ds):
    rows = dong(
        f"SELECT m.class_id FROM vam_class_mapping m "
        f"JOIN vam_dataset_binding b ON b.id=m.binding_id "
        f"JOIN dataset_class c ON c.id=m.class_id "
        f"WHERE b.dataset_id={int(ds)} AND c.dataset_id={int(ds)} "
        f"AND m.class_key='vehicle';"
    )
    if len(rows) != 1:
        raise RuntimeError(f"Bộ thử {ds} thiếu ánh xạ vehicle")
    return int(rows[0][0])


def gan_bo(p, ds, cls, version="kiem-tra-1"):
    assert ds in bo_thu and p in du_an_thu
    return call("POST", f"/vam/v1/projects/{p}/datasets", {
        "dataset_id": ds,
        "source_version": version,
        "classes": [{"class_id": cls, "key": "vehicle"}],
    }, U)


def xoa_bo(ds):
    assert ds in bo_thu
    return call("POST", f"/dataset/delete/{ds}", tok=U)


def xoa_anh(ds, i):
    assert ds in bo_thu
    return call("POST", "/data/deleteBatch",
                {"datasetId": ds, "ids": [i]}, U)


def da_don(ten, p, s, t):
    assert p in du_an_thu and t in viec_thu
    con = {
        "du_an": so(f"SELECT COUNT(*) FROM vam_project WHERE id={p};"),
        "thanh_vien": so(f"SELECT COUNT(*) FROM vam_member WHERE project_id={p};"),
        "gan_bo": so(f"SELECT COUNT(*) FROM vam_dataset_binding WHERE project_id={p};"),
        "doan": so(f"SELECT COUNT(*) FROM vam_sequence WHERE project_id={p};"),
        "khung": so(f"SELECT COUNT(*) FROM vam_frame WHERE sequence_id={s};"),
        "tep": so(f"SELECT COUNT(*) FROM vam_frame_asset WHERE sequence_id={s};"),
        "viec": so(f"SELECT COUNT(*) FROM vam_task WHERE id={t};"),
        "giao": so(f"SELECT COUNT(*) FROM vam_assignment WHERE task_id={t};"),
        "lich_su": so(f"SELECT COUNT(*) FROM vam_event WHERE task_id={t};"),
        "thao_tac": so(f"SELECT COUNT(*) FROM vam_operation WHERE task_id={t};"),
    }
    check(f"{ten}: dọn hết dự án ngầm",
          not any(con.values()), {k: v for k, v in con.items() if v})


def chua_tao(ds, ten):
    check(f"{ten}: không để lại dự án", so_du_an(ds) == 0)
    check(f"{ten}: không để lại liên kết", lien_ket(ds) == [])
    check(f"{ten}: không để lại lớp",
          so(f"SELECT COUNT(*) FROM dataset_class WHERE dataset_id={ds};") == 0)


def mo_moi(ten):
    ds, ids = bo_anh(ten)
    d = nhan(f"{ten}: mở", mo(ds, A, data=ids[41]),
             ds, "box2d", ids[41])
    t, p = d["task_id"], d["project_id"]
    return ds, ids, p, doan(t), t


def xin_khoa(t, tok, tab):
    assert t in viec_thu
    return expect(f"{tab}: lấy khóa", lock(t, tok, tab), 200, "OK")["lease_id"]


def nha_khoa(t, tok, tab, lease):
    assert t in viec_thu
    expect(f"{tab}: nhả khóa", free(t, tok, tab, lease), 204)


def giao_duyet(p, t, uid):
    expect("Thêm người duyệt vòng một",
           thanh_vien(p, r1, "review1"), 201, "OK")
    expect("Thêm người duyệt vòng hai",
           thanh_vien(p, r2, "review2"), 201, "OK")
    return step(t, "assign", U, annotator=uid, reviewer1=r1, reviewer2=r2)


print("-- Người và dự án đối chứng")
u, U = nguoi("tai")
a, A = nguoi("gan-a")
b, B = nguoi("gan-b")
m, M = nguoi("quan-ly")
r1, R1 = nguoi("duyet-mot")
r2, R2 = nguoi("duyet-hai")
ngoai, N = nguoi("ngoai")

lead = int(good("GET", "/user/logged", tok=login("lead"))["id"])
leads = {lead}
leads.update(
    int(x["id"]) for k, x in P.items()
    if k.lower().startswith("lead") and "id" in x
)

# M đã quản lý dự án khác. U chỉ là người tải ở lần mở đầu.
pm = project(M, f"Quản lý đối chứng {run}")
du_an_thu.add(pm)
check("Người quản lý có dự án riêng", m in vai(pm, "manager"))

mid = int(sql("SELECT id FROM model WHERE model_code='IMAGE_DETECTION' LIMIT 1;") or 1)

print("-- Loại dữ liệu, đăng nhập và giao dịch")
ds, ids = bo_anh("chinh")
khac, khac_ids = bo_anh("khac", (70, 71))
rong = tao_bo("IMAGE", "rong")
chu = tao_bo("TEXT", "chu")

r = mo(ds, None, data=ids[40])
check("Chưa đăng nhập không được mở",
      r[0] in (401, 403), f"HTTP {r[0]}")

expect("IMAGE thiếu kind", mo_thieu(ds, A), 400)
expect("IMAGE nhận kind null thì từ chối", mo(ds, A, None), 400)
expect("IMAGE không nhận box3d", mo(ds, A, "box3d"), 400)
expect("IMAGE không nhận loại lạ", mo(ds, A, "khac"), 400)
expect("TEXT không mở được", mo(chu, A, "box2d"), 400)
expect("TEXT thiếu kind cũng bị từ chối", mo_thieu(chu, A), 400)
expect("Bộ trống chưa thể mở", mo(rong, A), 409)
expect("Ảnh của bộ khác bị từ chối",
       mo(ds, A, data=khac_ids[70]), 400)

chua_tao(ds, "Mở sai")
chua_tao(rong, "Bộ trống")
chua_tao(chu, "Bộ chữ")
chua_tao(khac, "Bộ đối chứng")

print("-- Hai người mở đồng thời")
ra, rb = cung_luc(
    lambda: mo(ds, A, data=ids[42]),
    lambda: mo(ds, B, data=ids[41]),
)
da = nhan("A mở ảnh 42", ra, ds, "box2d", ids[42])
db = nhan("B mở ảnh 41", rb, ds, "box2d", ids[41])
p, ta, tb = da["project_id"], da["task_id"], db["task_id"]
s = doan(ta)

check("Hai người dùng chung dự án", db["project_id"] == p)
check("Hai người có hai việc riêng", ta != tb)
check("Hai việc dùng chung đoạn", doan(tb) == s)
check("Chỉ tạo một dự án", so_du_an(ds) == 1)
check("Chỉ một liên kết đúng nguồn",
      lien_ket(ds) == [[str(p), ban]], lien_ket(ds))
check("Tên dự án là tên bộ",
      sql(f"SELECT name FROM vam_project WHERE id={p};") == ten_bo[ds])
check("Chỉ tạo một đoạn", cac_doan(p) == {s})
check("Đoạn chứa đủ ảnh", anh_doan(s) == set(ids.values()))
check("Chỉ tạo hai việc box2d", so_viec(s, "box2d") == 2)
check("Không tạo việc thừa",
      so(f"SELECT COUNT(*) FROM vam_task WHERE sequence_id={s};") == 2)
check("A và B đều có vai gán", {a, b} <= vai(p, "annotator"))
check("Người tải là quản lý", u in vai(p, "manager"))
check("Các Lead đối chứng đều là quản lý", leads <= vai(p, "manager"))
check("Người mở thường không thành quản lý",
      not ({a, b, ngoai, m} & vai(p, "manager")))
viec_moi("Việc A", da, a, A)
viec_moi("Việc B", db, b, B)
expect("A không đọc việc riêng của B",
       call("GET", f"/vam/v1/tasks/{tb}", tok=A), 403)
expect("B không đọc việc riêng của A",
       call("GET", f"/vam/v1/tasks/{ta}", tok=B), 403)
expect("Người ngoài chưa mở không đọc việc",
       call("GET", f"/vam/v1/tasks/{ta}", tok=N), 403)
expect("Người tải quản lý được việc",
       call("GET", f"/vam/v1/tasks/{ta}", tok=U), 200, "OK")

print("-- Lớp của bộ và ánh xạ")
check("Tự tạo lớp còn thiếu",
      so(f"SELECT COUNT(*) FROM dataset_class WHERE dataset_id={ds};") > 0)
check("Lớp vehicle thuộc đúng bộ", lop_xe(ds) > 0)

mapped = dong(
    f"SELECT m.class_key,c.dataset_id FROM vam_class_mapping m "
    f"JOIN vam_dataset_binding b ON b.id=m.binding_id "
    f"JOIN dataset_class c ON c.id=m.class_id "
    f"WHERE b.dataset_id={ds};"
)
check("Mọi ánh xạ trỏ về đúng bộ",
      bool(mapped) and all(int(d) == ds for _, d in mapped))
check("Không gắn trùng khóa lớp",
      len(mapped) == len({k for k, _ in mapped}))

catalogue = good("GET", f"/vam/v1/projects/{p}/classes", tok=U)["classes"]
can = {
    x["key"] for x in catalogue
    if set(x["kinds"]) & {"box2d", "mask2d", "box3d"}
}
check("Gắn đủ lớp vẽ hộp và mặt nạ",
      bool(can) and can <= {k for k, _ in mapped},
      sorted(can - {k for k, _ in mapped}))

print("-- Mở lại, đổi loại và người quản lý")
lai = nhan("A mở lại ở ảnh khác", mo(ds, A, data=ids[43]),
           ds, "box2d", ids[43])
check("Mở ảnh khác cùng đoạn vẫn là việc cũ", lai["task_id"] == ta)
dau = nhan("A mở cả bộ", mo(ds, A), ds, "box2d")
check("Mở cả bộ dùng lại việc cũ", dau["task_id"] == ta)
check("Số khung giữ theo tên ảnh",
      (da["frame"], db["frame"], dau["frame"]) == (42, 41, 40))

mask = nhan("A mở mặt nạ", mo(ds, A, "mask2d", ids[42]),
            ds, "mask2d", ids[42])
check("Đổi loại tạo việc khác",
      mask["task_id"] not in (ta, tb)
      and mask["project_id"] == p and doan(mask["task_id"]) == s)
mask2 = nhan("A mở lại mặt nạ", mo(ds, A, "mask2d", ids[41]),
             ds, "mask2d", ids[41])
check("Mặt nạ dùng lại việc đúng loại", mask2["task_id"] == mask["task_id"])
check("Một việc mỗi loại của A",
      so_viec(s, "box2d", a) == so_viec(s, "mask2d", a) == 1)

dm = nhan("Quản lý dự án khác mở bộ", mo(ds, M), ds, "box2d")
check("Người đang quản lý có thêm vai quản lý",
      m in vai(p, "manager") and m in vai(p, "annotator"))
check("Quản lý có việc gán riêng",
      dm["task_id"] not in (ta, tb) and dm["project_id"] == p)

print("-- Một người bấm hai lần cùng lúc")
doi, doi_ids = bo_anh("bam-doi")
r0, r1bam = cung_luc(
    lambda: mo(doi, A, data=doi_ids[40]),
    lambda: mo(doi, A, data=doi_ids[43]),
)
d0 = nhan("Lần bấm thứ nhất", r0, doi, "box2d", doi_ids[40])
d1 = nhan("Lần bấm thứ hai", r1bam, doi, "box2d", doi_ids[43])
sd = doan(d0["task_id"])
check("Hai lần bấm có cùng việc và dự án",
      d0["task_id"] == d1["task_id"]
      and d0["project_id"] == d1["project_id"])
check("Mỗi lần bấm trả khung của nó", d0["frame"] != d1["frame"])
check("Bấm đôi chỉ sinh một dự án", so_du_an(doi) == 1)
check("Bấm đôi chỉ sinh một đoạn", cac_doan(d0["project_id"]) == {sd})
check("Bấm đôi chỉ sinh một việc",
      so(f"SELECT COUNT(*) FROM vam_task WHERE sequence_id={sd};") == 1
      and so_viec(sd, "box2d", a) == 1)

print("-- Người tải tự mở và giữ lớp cũ")
co_lop, cl_ids = bo_anh("co-lop")
cu = tao_lop(co_lop)
dc = nhan("Người tải tự mở", mo(co_lop, U, data=cl_ids[40]),
          co_lop, "box2d", cl_ids[40])
pc = dc["project_id"]
check("Người tải vừa quản lý vừa gán",
      u in vai(pc, "manager") and u in vai(pc, "annotator"))
check("Dùng lại lớp vehicle có sẵn", lop_xe(co_lop) == cu)
check("Không tạo trùng lớp đã có",
      so(f"SELECT COUNT(*) FROM dataset_class WHERE dataset_id={co_lop} "
         f"AND LOWER(name)='vehicle' AND tool_type='BOUNDING_BOX';") == 1)

print("-- Series")
series = tao_bo("IMAGE", "series")
nap(series, zip_anh((50, 51, 52), "scene_x"), "series")
scenes = dong(
    f"SELECT id,name FROM `data` WHERE dataset_id={series} "
    f"AND type='SCENE' AND is_deleted=0;"
)
check("ZIP tạo đúng một series", len(scenes) == 1, scenes)
scene = int(scenes[0][0])
con = du_lieu(series, scene)
check("Series có đủ ba ảnh", set(con) == {50, 51, 52}, sorted(con))

sc = nhan("Bấm dòng series", mo(series, A, data=scene),
          series, "box2d")
sc2 = nhan("Bấm ảnh trong series", mo(series, A, data=con[52]),
           series, "box2d", con[52])
check("Bấm series mở khung đầu", sc["frame"] == 50)
check("Ảnh con dùng chung việc với series", sc["task_id"] == sc2["task_id"])
check("Đoạn series chỉ có ảnh con",
      anh_doan(doan(sc["task_id"])) == set(con.values()))
expect("Không nhận series của bộ khác",
       mo(ds, A, data=scene), 400)

print("-- Hai loại LiDAR")
for loai, tep in (
    ("LIDAR_FUSION", (D / "seg-s01-fusion.zip").read_bytes()),
    ("LIDAR_BASIC", zip_may()),
):
    ten = loai.lower()
    lidar = tao_bo(loai, ten)
    nap(lidar, tep, ten)
    lis = du_lieu(lidar)
    check(f"{loai}: đủ khung", set(lis) == {40, 41, 42, 43}, sorted(lis))
    expect(f"{loai}: không nhận box2d", mo(lidar, A, "box2d"), 400)
    expect(f"{loai}: không nhận mask2d", mo(lidar, A, "mask2d"), 400)

    l0 = nhan(f"{loai}: thiếu kind", mo_thieu(lidar, A), lidar, "box3d")
    l1 = nhan(f"{loai}: kind null", mo(lidar, A, None, lis[42]),
              lidar, "box3d", lis[42])
    l2 = nhan(f"{loai}: chọn box3d", mo(lidar, A, "box3d", lis[43]),
              lidar, "box3d", lis[43])
    check(f"{loai}: ba cách mở cùng việc",
          l0["task_id"] == l1["task_id"] == l2["task_id"])
    check(f"{loai}: đúng ba khung yêu cầu",
          (l0["frame"], l1["frame"], l2["frame"]) == (40, 42, 43))
    check(f"{loai}: đủ đám mây điểm",
          so(f"SELECT COUNT(DISTINCT idx) FROM vam_frame_asset "
             f"WHERE sequence_id={doan(l0['task_id'])} AND asset_key='cloud';") == 4)
    viec_moi(loai, l0, a, A)

print("-- Datasets vẫn đọc được")
check("Bộ mở vẫn có trong danh sách", co_trong_ds(ds, N))
check("Bộ mở vẫn có trong danh sách theo loại", co_theo_loai(ds, N))
expect("Người khác đọc được thông tin bộ",
       doc(f"/dataset/info/{ds}", N), 200, "OK")
page = expect("Người khác đọc được trang dữ liệu", trang(ds, N), 200, "OK")
check("Trang dữ liệu đủ bốn ảnh",
      {int(x["id"]) for x in page["list"]} == set(ids.values()))

chan_goc(ds, ids[42], U, "Bộ mở")
expect("Khai bộ khác cũng không lưu được nhãn",
       luu_goc(khac, ids[42], U), 403)
expect("Khai bộ khác cũng không lấy được khóa",
       khoa_goc(khac, ids[42], U), 403)

print("-- Tải thêm ảnh")
truoc = anh_doan(s)
nap(ds, zip_anh((60, 61, 62)), "them-anh")
tat_ca = du_lieu(ds)
check("Bộ có cả ảnh cũ và mới",
      set(tat_ca) == {40, 41, 42, 43, 60, 61, 62}, sorted(tat_ca))
check("Tải thêm chưa làm đổi đoạn cũ", anh_doan(s) == truoc)
page = expect("Trang dữ liệu đọc được ảnh mới", trang(ds, N), 200, "OK")
check("Trang dữ liệu có bảy ảnh",
      {int(x["id"]) for x in page["list"]} == set(tat_ca.values()))

them = nhan("Mở ảnh mới", mo(ds, A, data=tat_ca[61]),
            ds, "box2d", tat_ca[61])
sthem = doan(them["task_id"])
check("Ảnh mới ở dự án cũ", them["project_id"] == p)
check("Ảnh mới tạo việc và đoạn khác",
      them["task_id"] != ta and sthem != s)
check("Đoạn mới gom đủ ảnh chưa có đoạn",
      anh_doan(sthem) == {tat_ca[n] for n in (60, 61, 62)})
check("Không xáo trộn khung cũ", anh_doan(s) == truoc)
check("Chỉ có hai đoạn sau khi nạp thêm", cac_doan(p) == {s, sthem})

them2 = nhan("Bấm ảnh mới thứ hai", mo(ds, A, data=tat_ca[62]),
             ds, "box2d", tat_ca[62])
check("Không tạo thêm việc cho cùng đoạn mới",
      them2["task_id"] == them["task_id"])
cu2 = nhan("Quay về ảnh cũ", mo(ds, A, data=ids[42]),
           ds, "box2d", ids[42])
check("Ảnh cũ vẫn mở việc ban đầu", cu2["task_id"] == ta)

print("-- Tắt vai người gán")
expect("Quản lý tắt vai của B",
       thanh_vien(p, b, "annotator", False), 201, "OK")
check("B đã mất vai", b not in vai(p, "annotator"))
expect("B không mở lại được", mo(ds, B, data=ids[41]), 403)
expect("B không lách bằng loại khác", mo(ds, B, "mask2d", ids[41]), 403)
expect("B không lách bằng đoạn mới", mo(ds, B, data=tat_ca[61]), 403)
expect("B không đọc được việc cũ",
       call("GET", f"/vam/v1/tasks/{tb}", tok=B), 403)
check("Mở lại không tự bật vai",
      so(f"SELECT COUNT(*) FROM vam_member WHERE project_id={p} "
         f"AND user_id={b} AND role='annotator' AND active=0;") == 1)
check("Không sinh việc khác cho B",
      so_viec(s, "box2d", b) == 1 and so_viec(sthem, "box2d", b) == 0)

print("-- Nộp và giao người duyệt lần đầu")
tab = f"nop-{run}"
lease = xin_khoa(ta, A, tab)
try:
    expect("Lưu nhãn khi chưa có người duyệt",
           patch(ta, A, lease, [new("xe-a", "xe-1", [kf(40), kf(42)])]),
           200, "OK")
    v = rev(ta)
    truoc_nop = xem_viec(ta, A)
    expect("Chưa có hai người duyệt thì không nộp",
           step(ta, "submit", A, lease_id=lease), 409, "INVALID_STATE")
    sau_nop = xem_viec(ta, A)
    check("Nộp lỗi không đổi trạng thái",
          truoc_nop["state"] == sau_nop["state"] == "annotating")
    check("Nộp lỗi không đổi người và phiên bản",
          sau_nop["people"] == truoc_nop["people"] and rev(ta) == v)
    check("Nộp lỗi không mất nhãn", "xe-a" in labels(ta, A))
    expect("Nộp lỗi vẫn sửa tiếp được",
           patch(ta, A, lease, [new("xe-b", "xe-2", [kf(41)])]),
           200, "OK")
finally:
    nha_khoa(ta, A, tab, lease)

rev_truoc = rev(ta)
expect("Giao hai người duyệt lần đầu không cần lý do",
       giao_duyet(p, ta, a), 200, "OK")
giao = xem_viec(ta, U)
check("Giao thêm người duyệt không đổi phiên bản, người đang vẽ lưu tiếp được", rev(ta) == rev_truoc)
su_kien = lambda: sql(f"SELECT action,reason IS NULL FROM vam_event WHERE task_id={ta} ORDER BY id;").split("\n")
check("Lịch sử ghi giao thêm người duyệt, không ghi là đổi người", su_kien()[-1].split("\t") == ["assign", "1"], su_kien())
truoc = len(su_kien())
expect("Gửi lại đúng ba người", step(ta, "assign", U, annotator=a, reviewer1=r1, reviewer2=r2), 200, "OK")
check("Không ai đổi thì lịch sử không thêm dòng", len(su_kien()) == truoc, su_kien())
check("Ba vai được giao đúng người",
      {k: v["user_id"] for k, v in giao["people"].items()}
      == {"annotator": a, "review1": r1, "review2": r2})
check("Giao người duyệt vẫn ở bước gán",
      giao["state"] == "annotating")

dr = nhan("Người duyệt tự mở ảnh để gán",
          mo(ds, R1, data=ids[42]), ds, "box2d", ids[42])
check("Người duyệt không nhận nhầm việc của A",
      dr["task_id"] != ta and doan(dr["task_id"]) == s)
if dr["task_id"] != ta:
    viec_moi("Việc gán riêng của người duyệt", dr, r1, R1)

tab2 = f"duyet-{run}"
lease2 = xin_khoa(ta, A, tab2)
da_nop = False
try:
    r = step(ta, "submit", A, lease_id=lease2)
    da_nop = r[0] == 200
    ket = expect("Đủ người duyệt thì nộp được", r, 200, "OK")
    check("Chuyển đúng người duyệt vòng một",
          bool(ket) and ket["state"] == "review1" and ket["assignee"] == r1)
finally:
    if not da_nop:
        nha_khoa(ta, A, tab2, lease2)

print("-- Bộ do quản lý đưa vào dự án")
dich = project(U, f"Dự án nhận bộ {run}")
du_an_thu.add(dich)
dong_bo, dong_ids = bo_anh("dong")
cls = tao_lop(dong_bo)
expect("Không được dùng nguồn dành riêng",
       gan_bo(dich, dong_bo, cls, ban), 400)
check("Từ chối nguồn dành riêng không gắn bộ", lien_ket(dong_bo) == [])

expect("Quản lý gắn bộ thông thường",
       gan_bo(dich, dong_bo, cls), 201, "OK")
check("Bộ đóng có đúng nguồn",
      lien_ket(dong_bo) == [[str(dich), "kiem-tra-1"]])
check("Bộ đóng ẩn khỏi danh sách", not co_trong_ds(dong_bo, U))
check("Bộ đóng ẩn khỏi danh sách theo loại", not co_theo_loai(dong_bo, U))
expect("Người ngoài không mở được bộ đóng",
       mo(dong_bo, N, data=dong_ids[42]), 403)
expect("Quản lý cũng không dùng đường mở nhanh",
       mo(dong_bo, U, data=dong_ids[42]), 403)
expect("Bộ đóng không đọc được trang dữ liệu", trang(dong_bo, U), 403)
expect("Bộ đóng không đọc được thông tin",
       doc(f"/dataset/info/{dong_bo}", U), 403)
expect("Bộ đóng không đọc được một ảnh",
       doc(f"/data/info/{dong_ids[42]}", U), 403)
expect("Bộ đóng không đọc được nhiều ảnh",
       doc("/data/listByIds", U, dataIds=dong_ids[42]), 403)
expect("Bộ đóng không đọc được nhãn gốc",
       doc("/annotate/data/listByDataIds", U, dataIds=dong_ids[42]), 403)
expect("Bộ đóng không xuất được dữ liệu",
       doc("/data/export", U, datasetId=dong_bo), 403)
expect("Bộ đóng không xin được link tải lên",
       doc("/data/generatePresignedUrl", U,
           fileName="thu.zip", datasetId=dong_bo), 403)
expect("Bộ đóng không sửa được thông tin",
       call("POST", f"/dataset/update/{dong_bo}",
            {"name": f"doi-{run}", "type": "IMAGE"}, U), 403)
expect("Bộ đóng không thêm được lớp",
       call("POST", "/datasetClass/create", {
           "datasetId": dong_bo, "name": "moi",
           "color": "#fff", "toolType": "BOUNDING_BOX",
       }, U), 403)
expect("Bộ đóng không xóa được lớp",
       call("POST", f"/datasetClass/delete/{cls}", tok=U), 403)
chan_goc(dong_bo, dong_ids[42], U, "Bộ đóng")
expect("Bộ đóng không xóa được ảnh",
       xoa_anh(dong_bo, dong_ids[42]), 403)
expect("Bộ đóng không xóa được bộ", xoa_bo(dong_bo), 403)
check("Bộ đóng vẫn còn đủ ảnh", du_lieu(dong_bo) == dong_ids)
check("Mở nhanh không tạo dự án ngầm cho bộ đóng", so_du_an(dong_bo) == 0)

print("-- Xóa bộ chưa có nhãn")
dx, ix, px, sx, tx = mo_moi("xoa-bo")
expect("Chưa có nhãn và khóa thì xóa được bộ",
       xoa_bo(dx), 200, "OK")
check("Bộ đã bị xóa",
      so(f"SELECT COUNT(*) FROM dataset WHERE id={dx} AND is_deleted=0;") == 0)
da_don("Xóa bộ", px, sx, tx)

print("-- Xóa một ảnh chưa có nhãn")
di, ii, pi, si, ti = mo_moi("xoa-anh")
expect("Chưa có nhãn và khóa thì xóa được ảnh",
       xoa_anh(di, ii[41]), 200, "OK")
check("Chỉ xóa ảnh được chọn",
      du_lieu(di) == {n: i for n, i in ii.items() if n != 41})
da_don("Xóa ảnh", pi, si, ti)
di2 = nhan("Mở lại bộ sau khi xóa ảnh",
           mo(di, A, data=ii[42]), di, "box2d", ii[42])
check("Mở lại tạo dự án mới", di2["project_id"] != pi)
check("Đoạn mới không còn ảnh đã xóa",
      anh_doan(doan(di2["task_id"])) == set(ii.values()) - {ii[41]})

print("-- Chuyển bộ chưa có nhãn")
dc, ic, pc, sc, tc = mo_moi("chuyen")
cc = lop_xe(dc)
expect("Chuyển được bộ chỉ mới xem",
       gan_bo(dich, dc, cc), 201, "OK")
da_don("Chuyển bộ", pc, sc, tc)
check("Bộ chỉ còn liên kết với dự án nhận",
      lien_ket(dc) == [[str(dich), "kiem-tra-1"]])
check("Chuyển bộ không mất ảnh", du_lieu(dc) == ic)
expect("Bộ đã chuyển không mở nhanh được", mo(dc, A), 403)
check("Bộ đã chuyển ẩn khỏi Datasets", not co_trong_ds(dc, U))

print("-- Đang có khóa sửa")
dk, ik, pk, sk, tk = mo_moi("giu-khoa")
ck = lop_xe(dk)
tab3 = f"giu-{run}"
lk = xin_khoa(tk, A, tab3)
try:
    expect("Đang có khóa thì không xóa được bộ", xoa_bo(dk), 403)
    expect("Đang có khóa thì không xóa được ảnh",
           xoa_anh(dk, ik[40]), 403)
    expect("Đang có khóa thì không chuyển được bộ",
           gan_bo(dich, dk, ck), 409)
    check("Từ chối vẫn giữ liên kết ngầm",
          lien_ket(dk) == [[str(pk), ban]])
    check("Từ chối vẫn giữ đủ ảnh", du_lieu(dk) == ik)
    check("Từ chối vẫn giữ khóa",
          so(f"SELECT COUNT(*) FROM vam_task WHERE id={tk} "
             f"AND lease_owner={a} AND lease_until>UTC_TIMESTAMP(6);") == 1)
finally:
    nha_khoa(tk, A, tab3, lk)

expect("Nhả khóa chưa lưu nhãn thì chuyển được",
       gan_bo(dich, dk, ck), 201, "OK")
da_don("Chuyển sau khi nhả khóa", pk, sk, tk)

print("-- Đã có nhãn nhưng không còn khóa")
dn, inn, pn, sn, tn = mo_moi("co-nhan")
cn = lop_xe(dn)
tab4 = f"nhan-{run}"
ln = xin_khoa(tn, A, tab4)
try:
    expect("Lưu nhãn trước khi thử xóa",
           patch(tn, A, ln, [new("giu", "xe-giu", [kf(40), kf(42)])]),
           200, "OK")
finally:
    nha_khoa(tn, A, tab4, ln)

check("Việc có nhãn và không còn khóa",
      "giu" in labels(tn, A)
      and so(f"SELECT COUNT(*) FROM vam_task WHERE id={tn} "
             f"AND lease_until>UTC_TIMESTAMP(6);") == 0)

expect("Có nhãn thì không xóa được bộ", xoa_bo(dn), 403)
expect("Có nhãn thì không xóa được ảnh", xoa_anh(dn, inn[41]), 403)
expect("Có nhãn thì không chuyển được bộ",
       gan_bo(dich, dn, cn), 409)
check("Sau khi bị từ chối vẫn giữ bộ và dự án",
      lien_ket(dn) == [[str(pn), ban]] and du_lieu(dn) == inn)
check("Sau khi bị từ chối nhãn vẫn còn", "giu" in labels(tn, A))

print("-- Nhãn của người khác cũng phải được giữ")
dn2 = nhan("Người khác mở bộ có nhãn", mo(dn, B), dn, "box2d")
check("Việc khác chưa có nhãn", not labels(dn2["task_id"], B))
expect("Không xóa bộ vì việc khác đang có nhãn", xoa_bo(dn), 403)
expect("Không chuyển bộ vì việc khác đang có nhãn",
       gan_bo(dich, dn, cn), 409)
check("Nhãn của A vẫn nguyên", "giu" in labels(tn, A))

print("-- Đã giao duyệt nhưng chưa lưu nhãn")
dg, ig, pg, sg, tg = mo_moi("giao-chua-luu")
expect("Giao duyệt cho việc chưa lưu",
       giao_duyet(pg, tg, a), 200, "OK")
check("Đã giao duyệt nhưng chưa có nhãn", not labels(tg, A))
expect("Quản lý đã giao người duyệt thì bộ được giữ lại", xoa_bo(dg), 403)

print("-- Đã lấy mẫu nhưng chưa có nhãn")
dm3, im3, pm3, sm3, tm3 = mo_moi("lay-mau")
expect("Lead bốc mẫu cho việc chưa có nhãn",
       call("POST", f"/vam/v1/projects/{pm3}/samples",
            {"percent": 50, "task_ids": [tm3], "reason": "thử giữ bộ"},
            login("lead")), 201, "OK")
expect("Đã lấy mẫu thì bộ được giữ lại", xoa_bo(dm3), 403)
check("Từ chối vẫn giữ liên kết và ảnh",
      lien_ket(dm3) == [[str(pm3), ban]] and du_lieu(dm3) == im3)

print("-- Bấm ảnh nằm ngoài việc đang có")
do, io_, po, so_, to = mo_moi("ngoai-viec")
sql(f"UPDATE vam_task SET first_idx=42 WHERE id={to};")
trong = nhan("Mở ảnh thuộc việc cũ", mo(do, A, data=io_[43]),
             do, "box2d", io_[43])
check("Ảnh thuộc việc cũ thì mở lại việc cũ", trong["task_id"] == to)
ngoai = nhan("Mở ảnh ngoài việc cũ", mo(do, A, data=io_[40]),
             do, "box2d", io_[40])
check("Việc mở ra có chứa ảnh vừa bấm",
      ngoai["task_id"] != to
      and so(f"SELECT COUNT(*) FROM vam_task WHERE id={ngoai['task_id']} "
             f"AND {ngoai['frame']} BETWEEN first_idx AND last_idx;") == 1)

print("-- Dự án mở nhanh có thêm bộ riêng")
dr, ir, pr, sr, tr = mo_moi("mo-nhanh")
rieng, _ = bo_anh("rieng")
expect("Gắn thêm bộ riêng", gan_bo(pr, rieng, tao_lop(rieng)), 201, "OK")
nhan("Quản lý dự án khác mở bộ", mo(dr, M, data=ir[42]), dr, "box2d", ir[42])
check("Quản lý dự án khác chỉ là người gán ở đây",
      m not in vai(pr, "manager") and m in vai(pr, "annotator"))

finish()
