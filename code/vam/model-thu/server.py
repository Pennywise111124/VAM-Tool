"""Hai dịch vụ mô hình để thử luồng của Xtreme1 trên máy không có GPU.

/image/recognition       mô hình thật: YOLOX-Tiny chạy bằng CPU
/pointCloud/recognition  GIẢ: luôn trả hai hộp cố định, chỉ tải tệp điểm về để chắc là tới được. Chỉ để thử đường đi của dữ liệu
"""
import json, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import cv2
import numpy as np
import onnxruntime

SIZE, SCORE, OVERLAP = 416, .25, .45
NAMES = """person|bicycle|car|motorcycle|airplane|bus|train|truck|boat|traffic light|fire hydrant|stop sign|parking meter|bench|bird|cat|dog|horse|sheep|cow|elephant|bear|zebra|giraffe|backpack|umbrella|handbag|tie|suitcase|frisbee|skis|snowboard|sports ball|kite|baseball bat|baseball glove|skateboard|surfboard|tennis racket|bottle|wine glass|cup|fork|knife|spoon|bowl|banana|apple|sandwich|orange|broccoli|carrot|hot dog|pizza|donut|cake|chair|couch|potted plant|bed|dining table|toilet|tv|laptop|mouse|remote|keyboard|cell phone|microwave|oven|toaster|sink|refrigerator|book|clock|vase|scissors|teddy bear|hair drier|toothbrush""".split("|")
FAKE_BOXES = [dict(label="CAR", confidence=.9, x=12, y=2.5, z=.75, dx=4.4, dy=1.8, dz=1.5, rotX=0, rotY=0, rotZ=.1),
              dict(label="PEDESTRIAN", confidence=.6, x=8, y=-3, z=.9, dx=.6, dy=.6, dz=1.8, rotX=0, rotY=0, rotZ=0)]
session = onnxruntime.InferenceSession("yolox_tiny.onnx", providers=["CPUExecutionProvider"])
cells = [(s, *np.meshgrid(np.arange(SIZE // s), np.arange(SIZE // s))) for s in (8, 16, 32)]
GRID = np.concatenate([np.stack([x.ravel(), y.ravel()], 1) for _, x, y in cells]); STRIDE = np.concatenate([np.full((x.size, 1), s) for s, x, _ in cells])


def detect(image):
    h, w = image.shape[:2]; scale = min(SIZE / h, SIZE / w); small = cv2.resize(image, (round(w * scale), round(h * scale)))
    sheet = np.full((SIZE, SIZE, 3), 114, np.float32); sheet[:small.shape[0], :small.shape[1]] = small
    out = session.run(None, {"images": sheet.transpose(2, 0, 1)[None]})[0][0]
    size = np.exp(out[:, 2:4]) * STRIDE; corner = (out[:, :2] + GRID) * STRIDE - size / 2; scores = out[:, 4:5] * out[:, 5:]; kind = scores.argmax(1); best = scores.max(1)
    boxes = np.concatenate([corner, size], 1) / scale; objects = []
    for k in np.unique(kind[best > SCORE]):
        pick = np.flatnonzero((kind == k) & (best > SCORE))
        for i in np.array(cv2.dnn.NMSBoxes(boxes[pick].tolist(), best[pick].tolist(), SCORE, OVERLAP)).ravel():
            x, y, bw, bh = boxes[pick[i]]; x2, y2 = min(x + bw, w), min(y + bh, h); x, y = max(x, 0), max(y, 0)
            objects.append(dict(label=NAMES[k], confidence=round(float(best[pick[i]]), 4), leftTopX=round(float(x), 2), leftTopY=round(float(y), 2), rightBottomX=round(float(x2), 2), rightBottomY=round(float(y2), 2)))
    return objects


def fetch(url):
    """Khi mở web bằng 127.0.0.1, link tệp cũng ghi 127.0.0.1 nên container không tới được. Khi đó đi qua nginx của Compose."""
    parts = urllib.parse.urlsplit(url)
    if parts.hostname in ("127.0.0.1", "localhost") or parts.hostname.endswith(".localhost"): url = urllib.parse.urlunsplit(parts._replace(netloc="nginx"))
    with urllib.request.urlopen(url, timeout=30) as r: return r.read()


def image(data):
    raw = fetch(data["url"])
    return detect(cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR))


def fake_cloud(data):
    if not fetch(data["pointCloudUrl"]).startswith((b"VERSION", b"#")): raise ValueError("Not a point cloud file")
    return FAKE_BOXES


ROUTES = {"/image/recognition": image, "/pointCloud/recognition": fake_cloud}


# Địa chỉ mô hình ảnh trong bảng model của Xtreme1 có dấu cách ở cuối nên phải bỏ đi
class Handler(BaseHTTPRequestHandler):
    def answer(self, status, body):
        body = json.dumps(body).encode(); self.send_response(status); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self): self.answer(200, {"code": "OK"})

    def do_POST(self):
        work = ROUTES.get(urllib.parse.unquote(self.path).strip()); start = time.time(); results = []
        if not work: return self.answer(404, {"code": "ERROR", "message": "Unknown path"})
        for data in json.loads(self.rfile.read(int(self.headers["Content-Length"])))["datas"]:
            try: objects = work(data); results.append(dict(id=data["id"], code="OK", message="", objects=objects, confidence=round(sum(o["confidence"] for o in objects) / len(objects), 4) if objects else 0))
            except Exception as e: results.append(dict(id=data.get("id"), code="ERROR", message=str(e)[:200], objects=[]))
        print(self.path, [(r["id"], r["code"], len(r["objects"])) for r in results], f"{time.time() - start:.2f}s", flush=True)  # không ghi link đã ký
        bad = next((r["message"] for r in results if r["code"] != "OK"), None)  # Xtreme1 chỉ xem mã ở ngoài cùng
        self.answer(200, dict(code="OK" if bad is None else "ERROR", message=bad or "", data=results))

    def log_message(self, *_): pass


ThreadingHTTPServer(("", 5000), Handler).serve_forever()
