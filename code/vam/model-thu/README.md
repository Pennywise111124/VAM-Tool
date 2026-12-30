# Dịch vụ mô hình để thử

Dùng khi máy không có GPU NVIDIA. Không dùng để gán nhãn thật.

| Loại | Chạy gì | Kết quả dùng được vào đâu |
|---|---|---|
| Ảnh | YOLOX-Tiny thật trên CPU, giấy phép Apache 2.0 | Thử luồng và xem gợi ý. Chưa đo độ chính xác |
| LiDAR | **Giả**, luôn trả hai hộp cố định | Chỉ thử luồng. Không nói gì về độ chính xác |

Từ `code/vam`, thêm tệp thứ hai vào lệnh Compose đang dùng. Không bật profile `model` cùng lúc.

```powershell
docker compose -p vamdev -f docker-compose.develop.yml -f docker-compose.model-thu.yml up -d --build model-thu
```

Mô hình nằm trong image, không đưa vào Git. Địa chỉ dịch vụ trong bảng `model` giữ nguyên.
