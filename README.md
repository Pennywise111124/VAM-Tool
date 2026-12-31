# VAM

Công cụ web để gán nhãn dữ liệu xe tự lái cho cả nhóm cùng làm: ảnh, đám mây điểm LiDAR và bản đồ HD. Quản lý tạo dự án và giao việc, người gán vẽ nhãn, hai người duyệt lần lượt, rồi xuất gói nhãn.

VAM phát triển từ [Xtreme1 v0.9.3](https://github.com/xtreme1-io/xtreme1/tree/v0.9.3), sửa trực tiếp frontend Vue 3 và backend Spring Boot. Đây là bản đang phát triển. [Kế hoạch](docs/01_PM_BA/04_Ke_hoach.md) ghi phần nào đã có, phần nào chưa.

## Chạy thử

Cần Docker. Từ gốc repo:

```powershell
Set-Location -LiteralPath ./code/vam
Copy-Item -LiteralPath ./.env.example -Destination ./.env
```

Điền các mật khẩu còn trống trong `.env`, rồi:

```powershell
docker compose -p vamdev build backend frontend
docker compose -p vamdev up -d
```

Mở `http://127.0.0.1:8190`. Cách tạo tài khoản đầu tiên, tạo việc mẫu và xử lý lỗi ở [mục 17](docs/00_Dung_chung/17_Moi_truong.md).

## Trong repo có gì

- [code/vam](code/vam/README.md) là ứng dụng: frontend, backend và cấu hình triển khai.
- [code/tests](code/README.md) là các bài kiểm tra, [code/tools](code/README.md) là công cụ đổi dữ liệu.
- [docs](docs/README.md) là tài liệu theo vai trò, từ yêu cầu tới kiểm thử.

## Đóng góp

Tạo nhánh từ `main`, mở PR vào `main`. [Quy ước](docs/00_Dung_chung/18_Quy_uoc.md) ghi mỗi khu sửa tệp nào và các tệp phải báo trước khi sửa. Không đưa lên mật khẩu, khóa API, dữ liệu gốc của dataset như Waymo, nuScenes, hay tệp nặng.

## Giấy phép

Phần mã từ Xtreme1 theo [Apache License 2.0](code/vam/LICENSE.txt). Nhóm đã sửa đổi mã này. Phần lấy từ CVAT giữ giấy phép MIT, ghi trong [THIRD_PARTY_LICENSES.md](code/vam/frontend/THIRD_PARTY_LICENSES.md).
