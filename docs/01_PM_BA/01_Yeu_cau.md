# 01 · Phân tích yêu cầu và phạm vi nghiệm thu

[Tất cả vai trò](../README.md) · [Thư mục này](README.md) · Triển khai VAM trên Xtreme1 v0.9.3 · Đợt 1

VAM giúp một nhóm gán nhãn dữ liệu xe tự hành, kiểm tra chéo và xuất lại kết quả có thể truy nguồn. Đơn vị bàn giao là một nhiệm vụ trên một đoạn dữ liệu, một khoảng khung hình và một loại nhãn. Một đoạn có thể chia thành nhiều nhiệm vụ. Dùng cùng mã đoạn và mốc thời gian để so chéo.

## Phân biệt yêu cầu đề bài và mục tiêu của nhóm

| Nguồn | Việc cần chứng minh | Cách xác nhận |
|---|---|---|
| Tuần 1–2 của đề bài | Hiểu hệ tọa độ, định dạng, công cụ và khoảng trống | Báo cáo nghiên cứu, đối chiếu lại trên dữ liệu chọn |
| Tuần 3–4 | Đăng nhập từ xa, nạp chuỗi, hiển thị, gán hoặc sửa ít nhất một loại, dùng chung máy chủ | Hai máy mở cùng nhiệm vụ 2D. A lưu, B đọc đúng phiên bản, nhận xét và xem lại sau khi khởi động lại |
| Đầu ra toàn dự án | Hộp và phân đoạn trên ảnh lẫn đám mây điểm, bản đồ HDMap | Cả năm có tạo, sửa, lưu, duyệt, xuất và nhập lại. Kiểm theo TC-11 đến TC-17 |
| Năng suất và QC | Hiệu chuẩn, tư thế xe, nội suy, gợi ý AI, lan nhãn, xử lý hàng loạt, phím tắt và phát hiện lỗi | [16 · Tự động hóa và kiểm tra chất lượng](../07_AI_QC/16_Tu_dong_hoa.md), TC-24 đến TC-42. Demo một gợi ý được sửa và một gợi ý bị từ chối |
| Tuần 5–6 | Đánh giá đồng thời, toàn vẹn, tốc độ và độ chính xác | [23 · Đo hiệu năng, năng suất và chất lượng](../09_QA/23_Danh_gia.md) và [26 · Báo cáo kỹ thuật và kịch bản demo](../00_Dung_chung/26_Bao_cao_demo.md), kèm nhật ký và giới hạn cho từng loại |

## Phạm vi theo mốc nội bộ

- **v0.5, 03/01.** Đang đề xuất lùi sang 06/01, chờ Lead chốt, lý do ở [mục 04](04_Ke_hoach.md). Một đoạn Waymo Perception v1 có bản đồ, bốn vai, hai vòng duyệt cho mọi nhiệm vụ, 5 người thật làm 5 việc trong 30 phút. Mục tiêu nhóm cao hơn luồng tối thiểu của đề. Chưa có dữ liệu được phép sử dụng thì thử mẫu tự tạo và ghi riêng phần thiếu.
- **v1.0, mục tiêu 10/01.** Lùi phát hành nếu chưa đủ điều kiện mục 21. Tích hợp tính năng ưu tiên và kiểm tra mục tiêu tải 100 phiên trong NFR-09. Đây là mục tiêu ghi trong tài liệu nhóm. Dữ liệu thử dùng chung tài khoản chưa đủ chứng minh phân quyền của 100 người.
- **Cuối Phase 3.** Đo cả năm tác vụ, lưu kịch bản tái lập, bàn giao hướng dẫn, bản demo, lỗi tồn và hướng phát triển. Tạm loại huấn luyện mô hình riêng, ứng dụng di động và nhập trực tiếp nhiều bộ dữ liệu.

## Sổ quyết định

| Mã | Trạng thái hiện tại | Việc cần làm |
|---|---|---|
| D-01 · Đã chốt | Ngày 29/12/2026, Lead xác nhận cả nhóm thống nhất chọn Xtreme1 v0.9.3 và mentor đã đồng ý. Đây là ngày ghi nhận, chưa có ngày trao đổi cụ thể. Quyết định thay hướng dùng lõi CVAT ngày 28/12 | Dùng lại pc-tool, công cụ ảnh và luồng dữ liệu sẵn có. Bổ sung có chọn lọc phần thiếu từ CVAT theo [mục 06](../02_Backend/06_Tich_hop_Xtreme1.md). Xem [E15 và giới hạn](../02_Backend/05_Kien_truc.md) |
| D-02 · Dữ liệu | Ba đoạn Waymo đã nạp thử, hình và nhãn từ v2, bản đồ lấy từ v1 cùng mã đoạn. Quyền truy cập cần kiểm tra riêng từng người | Dùng dữ liệu giả lập khi cần. Ghi TC-10 là “Bị chặn” nếu chưa có dữ liệu thật được phép dùng |
| D-03 · Nghiệm thu | Mốc v0.5 gồm 21 ca. Hai vòng duyệt áp dụng cho 100% việc | Giữ quy tắc ở [mục 02](02_Nghiep_vu.md). Thử lấy mẫu FR-11 trong môi trường riêng nếu được duyệt |
| D-04 · Hạ tầng | 100 phiên, mỗi phiên lưu mỗi 10 giây, đổi khung mỗi 5 giây. Mức đỉnh đổi mỗi giây chỉ dùng khảo sát | Chốt cấu hình máy đích, đo và lưu báo cáo riêng theo TC-45 |
| D-05 · Giấy phép | Lead duyệt ngày 29/12/2026 cho MySQL và MinIO nguyên bản, chạy thành dịch vụ riêng trong PoC nội bộ | Ngoại lệ NFR-07 giới hạn ở hai dịch vụ. Kiểm tra Connector/J, mã tích hợp từ CVAT và các phụ thuộc riêng theo [mục 20](../08_DevOps/20_Bao_mat.md) và TC-48 |
| D-06 · 3D segment và HD Map | Lead chốt ngày 30/12/2026. 3D segment lưu một tệp cho mỗi khung, v0.5 chỉ yêu cầu gán vật thể. HD Map gồm tim làn, vạch, mép đường, nạp từ Waymo v1 | Các phần còn lại làm ở đợt sau theo [mục 04](04_Ke_hoach.md#diem-hdmap) |

Khi nhận phản hồi, bổ sung ngày, người xác nhận, quyết định, liên kết biên bản và mã FR/TC cần đồng bộ. Không đổi trạng thái chỉ vì đã có lịch thử.

## Giả định để các phần làm việc cùng nhau

| Nội dung | Giả định làm việc | Ai ghi nhận và ảnh hưởng |
|---|---|---|
| Máy chủ | Dùng Spring Boot và MySQL của Xtreme1. Nhiệm vụ VAM có đường ghi riêng trong cùng backend | Kiểm tra quyền, API, migration, tệp và ánh xạ khung |
| Quyền người duyệt | Báo lỗi và duyệt toàn bộ ở cả hai vòng | Duyệt theo mẫu là thử nghiệm riêng FR-11 |
| Lớp nhãn | Xe, người đi bộ, xe đạp có người đi, biển báo cho hộp. Danh mục làn độc lập | Lập bảng đổi mã theo từng tác vụ, gắn phiên bản trước khi nạp |
| Hạ tầng | Máy nhóm trên mạng riêng trước, đo trên máy đích sau | Ghi cấu hình, quyền dữ liệu và chi phí thực tế trước quyết định thuê |

Tra cứu tại [03 · Đặc tả chức năng và truy vết yêu cầu](03_Chuc_nang.md). FR là hành vi cần làm được. NFR là ràng buộc như tốc độ, phân quyền và lưu trữ. Mỗi thay đổi ghi ngày, người xác nhận, lý do, mã yêu cầu, ca thử và mốc bị ảnh hưởng.
