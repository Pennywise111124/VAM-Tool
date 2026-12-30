FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir numpy==1.26.4 onnxruntime==1.19.2 opencv-python-headless==4.10.0.84
# YOLOX, Apache 2.0, https://github.com/Megvii-BaseDetection/YOLOX
ADD --checksum=sha256:427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7 --chmod=644 https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.onnx .
COPY server.py .
USER nobody
CMD ["python", "server.py"]
