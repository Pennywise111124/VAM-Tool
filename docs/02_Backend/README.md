# Backend và kiến trúc

[Toàn bộ vai trò](../README.md)

Trong backend Spring Boot, thử sửa một hộp và kiểm tra xe thứ hai cùng khung còn nguyên trước khi tích hợp các công cụ khác.

**Xtreme1 v0.9.3.** Đọc `backend/src/main/java/ai/basic/x1`, bắt đầu từ controller và use case lưu nhãn.

## Tài liệu chính

- [05 · Kiến trúc hệ thống](05_Kien_truc.md) · Đợt 1
- [06 · Tích hợp mã nguồn Xtreme1](06_Tich_hop_Xtreme1.md) · Đợt 1
- [07 · Mô hình dữ liệu và ràng buộc](07_Co_so_du_lieu.md) · Đợt 1
- [08 · Hợp đồng API](08_API.md) · Đợt 1
- [11 · Truy cập đồng thời và toàn vẹn dữ liệu](11_Dong_thoi.md) · Đợt 1

## Cần thống nhất với phần khác

- [02 · Quy tắc nghiệp vụ và phân quyền](../01_PM_BA/02_Nghiep_vu.md)
- [09 · Dữ liệu Waymo và gói nhãn VAM](../03_Data/09_Du_lieu.md)
- [17 · Dựng môi trường phát triển](../00_Dung_chung/17_Moi_truong.md)
- [20 · Quản lý truy cập, dữ liệu và giấy phép](../08_DevOps/20_Bao_mat.md)
- [22 · Bộ ca kiểm thử và biên bản](../09_QA/22_Test_cases.md)

## Bàn giao

API mẫu, phân quyền, giao dịch, ánh xạ dataset và dataId, lưu phiên bản, lịch sử và khóa sau duyệt.

Frontend kiểm tra phản hồi 409 và 423. QA chạy TC-01 đến TC-09 và TC-18A, TC-18B, TC-19, TC-20.

Ghi mã phiên bản, dữ liệu đã dùng, điều kiện thử, kết quả và lỗi còn lại trong minh chứng Phase 2. Chỉ lưu dữ liệu được phép chia sẻ.
