# VAM

VAM là ứng dụng web để nhiều người cùng gán nhãn dữ liệu xe tự lái: ảnh camera, đám mây điểm LiDAR và HD Map. Lead tạo dự án, quản lý giao việc, người gán vẽ nhãn, hai người duyệt lần lượt, rồi xuất gói nhãn.

VAM phát triển từ [Xtreme1 v0.9.3](https://github.com/xtreme1-io/xtreme1/tree/v0.9.3), sửa trực tiếp frontend Vue 3 và backend Spring Boot. Đây là bản đang phát triển. Hình 2D, mặt nạ 2D và hộp 3D đã dùng được từ giao việc tới xuất gói. Phần đã có và còn thiếu của từng chức năng ghi ở [mục 03](docs/01_PM_BA/03_Chuc_nang.md#hien-trang).

## Chạy thử

Cần Git và Docker Desktop:

```powershell
git clone https://github.com/Pennywise111124/VAM-Tool.git
cd VAM-Tool/code/vam
docker compose up -d
```

Lệnh cuối tải bản đã build sẵn rồi bật VAM. Mở `http://127.0.0.1:8190`, bấm **Sign up** và đăng ký bằng `lead@vam.local` để có tài khoản Lead.

## Mở trang nào

| Bạn muốn | Mở |
|---|---|
| Dựng VAM trên máy mình, build lại phần đã sửa | [Mục 17](docs/00_Dung_chung/17_Moi_truong.md) |
| Dùng VAM để gán nhãn hoặc duyệt | [Mục 24](docs/00_Dung_chung/24_Su_dung.md) |
| Sửa mã | [AGENTS.md](AGENTS.md) |
| Tra tài liệu kỹ thuật | [docs](docs/README.md) |
| Xem cấu trúc mã và các bài thử | [code](code/README.md) |

## Giấy phép

Mã từ Xtreme1 theo [Apache License 2.0](code/vam/LICENSE.txt), nhóm đã sửa đổi mã này. Phần lấy từ CVAT giữ giấy phép MIT, ghi trong [THIRD_PARTY_LICENSES.md](code/vam/frontend/THIRD_PARTY_LICENSES.md).
