# VAM · Team 3

Ứng dụng gán nhãn ảnh và LiDAR của nhóm phát triển từ [Xtreme1 v0.9.3](https://github.com/xtreme1-io/xtreme1/tree/v0.9.3). Nhóm đã sửa mã nguồn, giữ nguyên [giấy phép Apache 2.0](LICENSE.txt) của bản gốc.

## Build từ gốc repo

```powershell
Set-Location -LiteralPath ./code/vam
Copy-Item -LiteralPath ./.env.example -Destination ./.env   # rồi điền các mật khẩu
docker compose -p vamdev config --quiet
docker compose -p vamdev build backend frontend
```

Hai image mang tên `vam-backend:dev` và `vam-frontend:dev`. Build trước khi chạy. Tạo cấu hình riêng theo [mục 17](../../docs/00_Dung_chung/17_Moi_truong.md). Compose dừng ngay nếu `.env` thiếu mật khẩu MySQL, MinIO hoặc khóa JWT. Dùng dữ liệu thử, volume riêng và giới hạn cổng truy cập.

## Vị trí sửa mã

- [Frontend](frontend/README.md) gồm trang quản lý và ba trình vẽ cho ảnh, đám mây điểm và văn bản.
- [Backend](backend/README.md) dùng Java 11 và Spring Boot. Xem [kiến trúc](../../docs/02_Backend/05_Kien_truc.md) và [điểm tích hợp](../../docs/02_Backend/06_Tich_hop_Xtreme1.md).
- `.github/workflows/pr.yml` và `.github/ci-verify/` là bài dựng thử và kiểm tra của bản gốc. Chưa tự chạy, vì GitHub chỉ đọc `.github/` ở gốc repo.

## Tương thích

Giữ tên gói Java `ai.basic.x1`, định danh MySQL, bucket, khóa Redis, phiên bản định dạng xuất và giá trị API `XTREME1`. Giữ nguyên địa chỉ dịch vụ bên ngoài, SDK, dữ liệu mẫu, tài liệu nguồn và tên image phụ trợ do bên thứ ba phát hành.
