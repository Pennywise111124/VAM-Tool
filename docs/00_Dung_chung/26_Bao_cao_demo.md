# 26 · Báo cáo kỹ thuật và kịch bản demo

[Mục lục](../README.md)

## Hồ sơ cần có trước buổi kiểm tra

Ghi tag Xtreme1 v0.9.3, commit nhóm, cấu hình, quyền sử dụng dữ liệu, năm mã nhiệm vụ và phiên bản từng bản nghiệm thu. Gắn minh chứng trực tiếp vào [phiếu QA](../09_QA/Mau_nghiem_thu.csv). Kiểm tra các đường lưu ở [mục 06](../02_Backend/06_Tich_hop_Xtreme1.md).

Số liệu Phase 1 như E11 và E15 chỉ để tham khảo, phải đo lại trên bản VAM trước khi đưa vào báo cáo.

## Kịch bản demo 12 phút khi đã có bản tích hợp

Chuẩn bị hai máy qua mạng riêng, bốn tài khoản tương ứng quản lý, người gán và hai người duyệt. Mỗi vai dùng phiên trình duyệt tách biệt. Dùng việc 12 đang gán, bốn bản đã nghiệm thu của việc 13–16, một bản sao riêng thử xung đột và một dự án trống để nhập. Dùng cảnh tự tạo nếu quyền dữ liệu thật chưa rõ. Kiểm tra trước quyền xuất, nhập và khả năng khôi phục dữ liệu mẫu.

| Phút | Thao tác | Người xem cần thấy |
|---|---|---|
| 0–2 | Quản lý mở đoạn đã nạp và lịch sử phân công. Người gán mở việc 12 trên máy khác | Cùng mã đoạn và phạm vi 40–43. Chỉ người đang giữ khóa được sửa |
| 2–4 | Xem 41 được tính từ hai mốc 40 và 42. Sửa hộp ở 41 để thành mốc, lưu, rồi bỏ mốc bằng K. Đánh dấu ra khỏi cảnh ở 43. Nộp bài có sẵn một lỗi về chiều rộng hộp ở 42 theo [mục 08](../02_Backend/08_API.md) | Khung 41 đổi giữa mốc và hộp được tính, 42 vẫn bị che, 43 không còn hộp. Vòng 1 nhận bài |
| 4–6 | Vòng 1 chuyển tiếp. Vòng 2 tạo góp ý, trả bài. Người gán sửa, trả lời và nộp lại | Nhiệm vụ quay về vòng 1. Vòng 1 chuyển tiếp được với góp ý vòng 2 đã trả lời |
| 6–8 | Vòng 2 thử nghiệm thu trước khi đóng lỗi, đóng lỗi rồi thử lại. Thử sửa bản đã duyệt | Lần đầu bị chặn, lần sau có đúng một bản nghiệm thu bất biến |
| 8–10 | Mở bốn bản còn lại. Trên bản sao riêng, trình bày hai kết quả TC-18A và TC-18B | Mặt nạ còn lỗ, hộp nghiêng đúng hướng, điểm đúng cá thể và làn còn đúng nhánh. Khóa cũ trả 423, phiên bản cũ khi còn khóa trả 409 |
| 10–12 | Quản lý xuất đủ năm loại vào một gói, nhập vào dự án trống rồi mở biên bản | So từng loại theo mã nguồn. Không có hộp ở khung đã đánh dấu ra khỏi cảnh. Chỉ ra ca chưa chạy và lỗi còn lại |

**Giới hạn của demo.** Bốn tài khoản minh họa phân quyền. TC-04 cần nhật ký 20 việc qua hai vòng. TC-20 cần năm người làm đồng thời 30 phút. TC-45 có phép đo tải riêng. Mở [phiếu nghiệm thu](../09_QA/Mau_nghiem_thu.csv) đã điền cho đúng phiên bản để giải thích từng kết quả. Nếu mạng lỗi, trình bày log hoặc video được phép dùng và ghi rõ bước chưa chạy trực tiếp.

Kịch bản cần đủ năm loại nhãn. Ngày 31/12/2026 mới demo được hộp 2D, mặt nạ 2D và hộp 3D. Bổ sung nhãn điểm và làn sau khi TC-16 và TC-17 đạt.

## Khung báo cáo cuối

Ghi phiên bản, cấu hình phần cứng, dữ liệu và quyền, kiến trúc thực tế khác [05 · Kiến trúc hệ thống](../02_Backend/05_Kien_truc.md) ở đâu, ca đạt trên tổng ca, lỗi theo mức, tải và phục hồi. Liên kết nhật ký gốc. Mỗi số liệu cần số mẫu, cách đo và cùng một định nghĩa đơn vị theo [23 · Đo hiệu năng, năng suất và chất lượng](../09_QA/23_Danh_gia.md).

Bảng kết quả có năm hàng: hộp 2D, vùng 2D, hộp 3D, điểm 3D, HD Map. Các cột là số người và số mẫu, năng suất tay so với hỗ trợ, chất lượng tay so với hỗ trợ, hạn chế và bằng chứng. Ô chưa đo thì ghi chưa đo.

Bàn giao README chạy lại, mã phiên bản, cấu hình mẫu, hướng dẫn bốn vai, biên bản kiểm thử, báo cáo phục hồi và danh sách hạn chế. Lưu kết quả cuối vào báo cáo nhóm, log đã rà vào minh chứng. Xếp ưu tiên tiếp theo dựa trên lỗi sai quyền, mất nhãn, độ trễ và năng suất theo thứ tự ảnh hưởng thực tế.
