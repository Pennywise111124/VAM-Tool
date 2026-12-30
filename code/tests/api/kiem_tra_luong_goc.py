"""K04: nạp đoạn giả lập 40-43, lưu a17 và a18 qua API gốc, đọc lại và ghi ánh xạ."""
import hashlib, json, secrets, sys, time, urllib.parse, urllib.request, uuid, zipfile

D, BASE, TAG = sys.argv[1:4]
API = BASE + "/api"
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
seg = json.load(open(f"{D}/segment.json"))
res, fails = {"tag": TAG, "checks": []}, 0


def raw(m, u, data=None, h={}):
    try:
        with op.open(urllib.request.Request(u, data=data, method=m, headers=h), timeout=45) as r: return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()


def call(m, p, params=None, js=None, tok=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    st, b = raw(m, API + p + ("?" + urllib.parse.urlencode(params) if params else ""), json.dumps(js).encode() if js is not None else None, h)
    d = json.loads(b)
    if st != 200 or d.get("code") != "OK": raise RuntimeError(f"{p}: {st} {d.get('code')} {d.get('message')}")
    return d.get("data")


def check(n, ok, d=""):
    global fails
    fails += not ok; res["checks"].append({"name": n, "pass": bool(ok), "detail": str(d)}); print("PASS" if ok else "FAIL", n, d, flush=True)


def files(o):
    if isinstance(o, dict):
        if isinstance(o.get("file"), dict) and o["file"].get("url"): yield o["file"]
        for v in o.values(): yield from files(v)
    elif isinstance(o, list):
        for v in o: yield from files(v)


user, pw = f"k04_{uuid.uuid4().hex[:8]}@example.com", "K" + secrets.token_hex(8) + "1a"
call("POST", "/user/register", js={"username": user, "password": pw})
login = lambda: call("POST", "/user/login", js={"username": user, "password": pw})["token"]
tok = login()
res["mapping"] = []; res["labels"] = {}
opened = {}
for kind, z, tool in (("IMAGE", "seg-s01-front", "BOUNDING_BOX"), ("LIDAR_FUSION", "seg-s01-fusion", "CUBOID")):
    src = zipfile.ZipFile(f"{D}/{z}.zip")
    want = {n.split("/", 1)[1]: hashlib.sha256(src.read(n)).hexdigest() for n in src.namelist()}
    ds = call("POST", "/dataset/create", js={"name": f"{z}-{user[4:8]}", "type": kind}, tok=tok)["id"]
    pre = call("GET", "/data/generatePresignedUrl", {"fileName": z + ".zip", "datasetId": ds}, tok=tok)
    assert raw("PUT", pre["presignedUrl"], open(f"{D}/{z}.zip", "rb").read())[0] == 200
    ser = call("POST", "/data/upload", js={"fileUrl": pre["accessUrl"], "datasetId": ds, "source": "LOCAL", "dataFormat": "XTREME1"}, tok=tok)
    t = time.time(); rec = None
    while time.time() - t < 45:
        r = call("GET", "/data/findUploadRecordBySerialNumbers", {"serialNumbers": str(ser)}, tok=tok); rec = r[0] if r else None
        if rec and rec["status"] in ("PARSE_COMPLETED", "FAILED"): break
        time.sleep(1)
    check(f"{kind} nạp 4/4 khung", rec and rec["status"] == "PARSE_COMPLETED" and rec["parsedDataNum"] == rec["totalDataNum"] == 4 and not rec.get("errorMessage"), rec and rec.get("errorMessage"))
    items = sorted(call("GET", "/data/findByPage", {"pageNo": 1, "pageSize": 20, "datasetId": ds}, tok=tok)["list"], key=lambda i: int(i["name"]))
    ids = {int(i["name"]): i["id"] for i in items}
    check(f"{kind} tên khung 40-43", list(ids) == [40, 41, 42, 43], ids)
    same = n = 0
    for i in items:
        for c in i["content"]:
            for f in files(c):
                key = f"{c.get('name')}/{f['name']}"
                if key not in want: continue
                n += 1; ok = hashlib.sha256(raw("GET", f["url"])[1]).hexdigest() == want[key]; same += ok
                res["mapping"].append({"sequence": "s01", "frame": int(i["name"]), "timestamp_us": 1000000 + 100000 * (int(i["name"]) - 40), "sensor": {"IMAGE": "FRONT"}.get(kind, c.get("name")), "dataset": z, "dataId": i["id"], "file": key, "sha256": want[key], "match": ok})
    check(f"{kind} tệp đọc lại trùng SHA-256", n == same == len(want), f"{same}/{len(want)}")
    call("POST", "/datasetClass/create", js={"datasetId": ds, "name": "vehicle", "color": "#f39c12", "toolType": tool, "toolTypeOptions": {}, "attributes": []}, tok=tok)
    cls = call("GET", f"/datasetClass/findAll/{ds}", tok=tok)[0]["id"]

    def obj(v, frame):
        fid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{kind}-{v}-{frame}")); track = f"xe-{v[1:]}"
        a = {"id": fid, "classId": cls, "classValues": [], "trackId": track, "trackName": v, "sourceId": -1, "sourceType": "DATA_FLOW", "meta": {"classType": "vehicle", "color": "#f39c12"}}
        if kind == "IMAGE":
            x, y, w, h = seg["box2d"][v][str(frame)]
            a |= {"type": "BOUNDING_BOX", "contour": {"points": [{"x": x, "y": y}, {"x": x + w, "y": y}, {"x": x + w, "y": y + h}, {"x": x, "y": y + h}], "area": w * h, "rotation": 0}}
        else:
            b = seg["box3d"][v][str(frame)]
            a |= {"type": "3D_BOX", "frontId": fid, "contour": {"center3D": dict(zip("xyz", b["center"])), "size3D": dict(zip("xyz", b["size"])), "rotation3D": {"x": 0, "y": 0, "z": b["yaw"]}, "pointN": 0, "points": []}}
        return {"frontId": fid, "classId": cls, "classAttributes": a, "sourceId": -1, "sourceType": "DATA_FLOW"}

    def read(token):
        out = {}
        for d in call("GET", "/annotate/data/listByDataIds", {"dataIds": ",".join(map(str, ids.values()))}, tok=token) or []:
            for o in d.get("objects") or []:
                fr = next(k for k, v in ids.items() if v == d["dataId"])
                out[f"{fr}/{o['classAttributes']['trackName']}"] = {"id": o["id"], "contour": o["classAttributes"]["contour"], "track": o["classAttributes"]["trackId"]}
        return out

    opened[kind] = call("POST", "/data/annotate", js={"datasetId": ds, "dataIds": list(ids.values()), "operateItemType": "SINGLE_DATA"}, tok=tok)
    frames = [40, 42] if kind == "IMAGE" else [40, 41, 42, 43]
    infos = [{"dataId": ids[f], "objects": [obj(v, f) for v in ("a17", "a18")], "dataAnnotations": []} for f in frames]
    call("POST", "/annotate/data/save", js={"datasetId": ds, "dataInfos": infos}, tok=tok)
    first = read(login())
    exp = {f"{f}/{v}": o["classAttributes"]["contour"] for f, i in zip(frames, infos) for v, o in zip(("a17", "a18"), i["objects"])}
    check(f"{kind} mở lại bằng phiên mới, đủ a17 và a18", {k: v["contour"] for k, v in first.items()} == exp, sorted(first))
    # sửa a17 ở khung 42, gửi cả hai xe đúng như công cụ gốc
    edit = [obj(v, 42) for v in ("a17", "a18")]
    for v, o in zip(("a17", "a18"), edit): o["id"] = first[f"42/{v}"]["id"]
    c = edit[0]["classAttributes"]["contour"]
    if kind == "IMAGE":
        for p in c["points"]: p["x"] += 4
    else: c["center3D"]["x"] += 0.5
    call("POST", "/annotate/data/save", js={"datasetId": ds, "dataInfos": [{"dataId": ids[42], "objects": edit, "dataAnnotations": []}]}, tok=tok)
    second = read(login())
    check(f"{kind} sửa a17 khung 42, nhãn khác giữ nguyên", second.pop("42/a17")["contour"] == c and second == {k: v for k, v in first.items() if k != "42/a17"})
    # trả lại giá trị đối chứng
    for v, o in zip(("a17", "a18"), edit): o["classAttributes"] = obj(v, 42)["classAttributes"]
    call("POST", "/annotate/data/save", js={"datasetId": ds, "dataInfos": [{"dataId": ids[42], "objects": edit, "dataAnnotations": []}]}, tok=tok)
    res["labels"][kind] = {k: {"contour": v["contour"], "track": v["track"]} for k, v in sorted(read(login()).items())}
json.dump(res, open(f"{D}/result-{TAG}.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
json.dump({"user": user, "pw": pw, "records": opened, "base": BASE}, open(f"{D}/account-{TAG}.json", "w"))
print("records", opened, "fails", fails)
sys.exit(bool(fails))
