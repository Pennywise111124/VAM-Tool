# DevOps và quản trị truy cập

[Toàn bộ vai trò](../README.md)

Dựng máy dùng chung với dữ liệu thử, xác minh quyền và khôi phục trước thử tải.

**Xtreme1 v0.9.3.** Build cả frontend và backend, kiểm tra Nginx, MySQL, Redis, MinIO và phục hồi.

## Tài liệu chính

- [19 · Triển khai và vận hành](19_Van_hanh.md) · Đợt 2
- [20 · Quản lý truy cập, dữ liệu và giấy phép](20_Bao_mat.md) · Đợt 2

## Cần thống nhất với phần khác

- [05 · Kiến trúc hệ thống](../02_Backend/05_Kien_truc.md)
- [06 · Tích hợp mã nguồn Xtreme1](../02_Backend/06_Tich_hop_Xtreme1.md)
- [11 · Truy cập đồng thời và toàn vẹn dữ liệu](../02_Backend/11_Dong_thoi.md)
- [17 · Dựng môi trường phát triển](../00_Dung_chung/17_Moi_truong.md)
- [21 · Kế hoạch kiểm thử](../09_QA/21_Test_plan.md)
- [23 · Đo hiệu năng, năng suất và chất lượng](../09_QA/23_Danh_gia.md)

## Bàn giao

Cấu hình không chứa bí mật, sổ phiên bản và giấy phép, bằng chứng phục hồi, log tải.

Backend xác nhận dịch vụ và trạng thái. QA chạy TC-43 đến TC-49.

Ghi mã phiên bản, dữ liệu đã dùng, điều kiện thử, kết quả và lỗi còn lại trong minh chứng Phase 2. Chỉ lưu dữ liệu được phép chia sẻ.
