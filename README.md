# VAM

Công cụ web để gán nhãn dữ liệu xe tự lái cho cả nhóm cùng làm: ảnh, đám mây điểm LiDAR và bản đồ HD. Lead tạo dự án, quản lý giao việc, người gán vẽ nhãn, hai người duyệt lần lượt, rồi xuất gói nhãn.

VAM phát triển từ [Xtreme1 v0.9.3](https://github.com/xtreme1-io/xtreme1/tree/v0.9.3), sửa trực tiếp frontend Vue 3 và backend Spring Boot. Đây là bản đang phát triển. Hình 2D, mặt nạ 2D và hộp 3D đã đi hết luồng. 3D Segmentation và HD Map mới mở được để xem, chưa vẽ và lưu được. [Mục 03](docs/01_PM_BA/03_Chuc_nang.md) ghi phần nào đã có, phần nào chưa.

## Chạy thử

Cần Docker, Git và Python. Lần đầu làm theo [mục 17](docs/00_Dung_chung/17_Moi_truong.md), gồm đặt mật khẩu, build, tạo tài khoản Lead và tạo việc mẫu. Dựng xong thì mở `http://127.0.0.1:8190`.

## Trong repo có gì

- [code/vam](code/vam/README.md) là ứng dụng: frontend, backend và cấu hình triển khai.
- [code/tests](code/README.md) là các bài kiểm tra, [code/tools](code/README.md) là công cụ đổi dữ liệu.
- [AGENTS.md](AGENTS.md) là hướng dẫn làm việc cho thành viên và công cụ AI.
- [docs](docs/README.md) là tài liệu theo vai trò, từ yêu cầu tới kiểm thử.

## Đóng góp

Đọc [AGENTS.md](AGENTS.md) trước khi bắt đầu. Tạo nhánh từ `main`, mở PR vào `main`. [Quy ước](docs/00_Dung_chung/18_Quy_uoc.md) ghi mỗi khu sửa tệp nào và các tệp phải báo trước khi sửa. Không đưa lên mật khẩu, khóa API, dữ liệu gốc của dataset như Waymo, nuScenes, hay tệp nặng.

## Giấy phép

Phần mã từ Xtreme1 theo [Apache License 2.0](code/vam/LICENSE.txt). Nhóm đã sửa đổi mã này. Phần lấy từ CVAT giữ giấy phép MIT, ghi trong [THIRD_PARTY_LICENSES.md](code/vam/frontend/THIRD_PARTY_LICENSES.md).
