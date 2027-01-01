# Frontend, UI/UX và 2D

[Toàn bộ vai trò](../README.md)

Các trang quản lý, trang việc và trình vẽ ảnh.

**Xtreme1 v0.9.3.** Trong `code/vam/frontend`: trang quản lý ở `main/src/views/vam`, trình vẽ ảnh ở `image-tool/src/businessNew/vam`, phần dùng chung ba ứng dụng ở `shared`. Người giữ từng thư mục xem [mục 18](../00_Dung_chung/18_Quy_uoc.md#khu). [Mở mockup](mockup/VAM_mockup.html) để đối chiếu sáu màn hình.

## Tài liệu chính

- [12 · Thiết kế màn hình và tương tác](12_UI_UX.md)
- [13 · Gán nhãn trên ảnh 2D](13_Editor_2D.md)

## Cần thống nhất với phần khác

- [02 · Quy tắc nghiệp vụ và phân quyền](../01_PM_BA/02_Nghiep_vu.md)
- [06 · Tích hợp mã nguồn Xtreme1](../02_Backend/06_Tich_hop_Xtreme1.md)
- [08 · Hợp đồng API](../02_Backend/08_API.md)
- [09 · Dữ liệu Waymo và gói nhãn VAM](../03_Data/09_Du_lieu.md)
- [11 · Truy cập đồng thời và toàn vẹn dữ liệu](../02_Backend/11_Dong_thoi.md)
- [16 · Tự động hóa và kiểm tra chất lượng](../07_AI_QC/16_Tu_dong_hoa.md)
- [22 · Bộ ca kiểm thử và biên bản](../09_QA/22_Test_cases.md)

## Bàn giao

Màn hình theo vai, nháp, thông báo lỗi, hộp, mặt nạ và kịch bản duyệt.

Frontend 3D và HDMap nhận sự kiện đổi khung. QA kiểm tra TC-13, TC-14, TC-21, TC-38.
