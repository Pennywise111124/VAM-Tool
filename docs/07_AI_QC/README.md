# AI và QC tự động

[Toàn bộ vai trò](../README.md)

Chọn một thao tác hỗ trợ có đáp án trước khi xử lý hàng loạt.

**Xtreme1 v0.9.3.** Đo AIBox trong pc-tool trên cùng bộ xe chuẩn trước khi bật hỗ trợ theo lô.

## Tài liệu chính

- [16 · Tự động hóa và kiểm tra chất lượng](16_Tu_dong_hoa.md) · Đợt 2

## Cần thống nhất với phần khác

- [03 · Đặc tả chức năng và truy vết yêu cầu](../01_PM_BA/03_Chuc_nang.md)
- [08 · Hợp đồng API](../02_Backend/08_API.md)
- [09 · Dữ liệu Waymo và gói nhãn VAM](../03_Data/09_Du_lieu.md)
- [10 · Hình học và hệ tọa độ](../06_Geometry_HDMap/10_Hinh_hoc.md)
- [13 · Gán nhãn trên ảnh 2D](../04_Frontend_2D/13_Editor_2D.md)
- [14 · Hộp 3D và phân đoạn điểm](../05_Frontend_3D/14_Editor_3D.md)
- [15 · Biên tập bản đồ HDMap](../06_Geometry_HDMap/15_HDMap.md)
- [23 · Đo hiệu năng, năng suất và chất lượng](../09_QA/23_Danh_gia.md)

## Bàn giao

Mẫu gợi ý có thể hủy, bộ lỗi cài sẵn, bảng ngưỡng và tỷ lệ báo sai.

Frontend tách lớp nháp. QA kiểm tra từ chối gợi ý, không ghi đè nhãn tay và tác động đến năng suất.

Ghi mã phiên bản, dữ liệu đã dùng, điều kiện thử, kết quả và lỗi còn lại trong minh chứng Phase 2. Chỉ lưu dữ liệu được phép chia sẻ.
