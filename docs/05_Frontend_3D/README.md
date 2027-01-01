# Frontend 3D

[Toàn bộ vai trò](../README.md)

Kiểm tra thứ tự điểm và hệ trục trước khi gắn các góc nhìn.

**Xtreme1 v0.9.3.** Trong `code/vam/frontend`: hộp 3D ở `pc-tool/src/vam`, nhãn điểm ở `pc-tool/src/vam/points`, phần dùng chung ở `shared`. Người giữ từng thư mục xem [mục 18](../00_Dung_chung/18_Quy_uoc.md#khu).

## Tài liệu chính

- [14 · Hộp 3D và phân đoạn điểm](14_Editor_3D.md)

## Cần thống nhất với phần khác

- [06 · Tích hợp mã nguồn Xtreme1](../02_Backend/06_Tich_hop_Xtreme1.md)
- [08 · Hợp đồng API](../02_Backend/08_API.md)
- [09 · Dữ liệu Waymo và gói nhãn VAM](../03_Data/09_Du_lieu.md)
- [10 · Hình học và hệ tọa độ](../06_Geometry_HDMap/10_Hinh_hoc.md)
- [12 · Thiết kế màn hình và tương tác](../04_Frontend_2D/12_UI_UX.md)
- [16 · Tự động hóa và kiểm tra chất lượng](../07_AI_QC/16_Tu_dong_hoa.md)
- [23 · Đo hiệu năng, năng suất và chất lượng](../09_QA/23_Danh_gia.md)

## Bàn giao

Hộp đồng bộ, lựa chọn điểm đúng chỉ số gốc, mẫu kiểm tra sau lưu và kết quả FPS.

Data xác minh mã điểm và phiên bản. QA chạy TC-15, TC-16, TC-43 và TC-44.
