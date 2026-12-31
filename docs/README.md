# VAM · Tài liệu theo vai trò

**Core đã chốt là Xtreme1 v0.9.3.** Nhóm sửa trực tiếp frontend Vue 3 và backend Java Spring Boot, giữ trình vẽ ảnh và LiDAR. Mục 05–08 chỉ rõ phần nào có sẵn, phần nào cần triển khai. Mã E là dữ liệu đo ở Phase 1. Mốc v0.5 và v1.0 là tiêu chí nghiệm thu của VAM.

**Hiện trạng ngày 31/12/2026.** Khung đã chạy với hộp 2D, mặt nạ 2D và hộp 3D: giao việc, gán, hai vòng duyệt, nghiệm thu, xuất và nhập lại. Điểm 3D, HD Map, QC tự động và AI chưa có. Xem [bảng hiện trạng](01_PM_BA/03_Chuc_nang.md) và [đầu ra từng giai đoạn](01_PM_BA/04_Ke_hoach.md).

## Bắt đầu từ việc bạn cần làm

| Mục tiêu | Đọc trước | Kết quả cần mang đi |
|---|---|---|
| Chạy bản nền | [Môi trường](00_Dung_chung/17_Moi_truong.md) · [Kiến trúc](02_Backend/05_Kien_truc.md) · [Điểm sửa trong mã](02_Backend/06_Tich_hop_Xtreme1.md) | Kiểm tra đúng tag, build hai image từ mã nguồn, mở được ảnh và cảnh LiDAR |
| Ghép luồng đầu tiên | [Kịch bản xe 17](01_PM_BA/04_Ke_hoach.md#xe-17) · [Mẫu dữ liệu](03_Data/09_Du_lieu.md) · [API](02_Backend/08_API.md) | Hai máy đọc đúng bản đã lưu, trả bài qua hai vòng, khóa rồi nhập lại |
| Chạy thử tuần đầu | [Kế hoạch](09_QA/21_Test_plan.md) · [Ca thử](09_QA/22_Test_cases.md) · [Phiếu ghi kết quả](09_QA/Mau_nghiem_thu.csv) | Ghi riêng 21 ca ở mốc v0.5 cùng minh chứng cho từng ca |
| Chuẩn bị bàn giao | [Cách đo](09_QA/23_Danh_gia.md) · [Kịch bản và khung báo cáo](00_Dung_chung/26_Bao_cao_demo.md) | Số liệu theo từng loại nhãn, cấu hình, lỗi tồn và đường dẫn log |

**Cách đọc mốc thời gian.** Tuần 1 của Phase 2 là tuần 3 toàn dự án, từ 28/12/2026 đến 03/01/2027. Tuần 2 của Phase 2 là tuần 4 toàn dự án, từ 04/01 đến 10/01/2027. Ba đợt bên dưới là thứ tự biên soạn tài liệu. Ngay từ tuần đầu cần dùng phần gán tay ở mục 13–15, máy chung và quyền ở mục 19–20, cùng 21 ca đầu ở mục 22.

**Nguồn đối chiếu.** Mục 02 quy định quyền và chuyển bước, 03 giữ mã yêu cầu, 08 quy định giao tiếp, 09–10 mô tả dữ liệu và hình học, 21–22 quy định cách chấm. [Mục 04](01_PM_BA/04_Ke_hoach.md) là kế hoạch và đầu ra từng giai đoạn.

## Tìm theo phần việc

Vào thư mục vai trò, đọc theo thứ tự gợi ý, sau đó dùng mục bàn giao để thống nhất đầu ra với phần liên quan. Một người kiêm nhiều phần có thể mở nhiều thư mục. Bốn vai trong ứng dụng được mô tả riêng trong [hướng dẫn sử dụng](00_Dung_chung/24_Su_dung.md).

| Thư mục | Việc bắt đầu |
|---|---|
| [Dùng chung](00_Dung_chung/README.md) | Dựng môi trường thử, hiểu cách làm việc, chạy kịch bản đầu cuối. |
| [PM và phân tích nghiệp vụ](01_PM_BA/README.md) | Theo dõi phạm vi đã chốt, xác định ưu tiên và phân biệt mục tiêu nội bộ với đầu ra đề bài. |
| [Backend và kiến trúc](02_Backend/README.md) | Sửa một trong hai hộp cùng khung. Kiểm tra hộp còn lại trong MySQL và trên máy thứ hai. |
| [Kỹ thuật dữ liệu](03_Data/README.md) | Chọn một đoạn hợp lệ, lập danh mục khung và kiểm tra nguồn dữ liệu. |
| [Frontend, UI/UX và 2D](04_Frontend_2D/README.md) | Mở rộng main và image-tool, đăng nhập, chọn việc, đồng bộ khung và vùng vẽ ảnh. |
| [Frontend 3D](05_Frontend_3D/README.md) | Kiểm tra thứ tự điểm và hệ trục trước khi gắn các góc nhìn. |
| [Hình học và HDMap](06_Geometry_HDMap/README.md) | Kiểm tra phép đổi trên số mẫu rồi đối chiếu ảnh, LiDAR và làn trên cùng khung. |
| [AI và QC tự động](07_AI_QC/README.md) | Chọn một thao tác hỗ trợ có đáp án trước khi xử lý hàng loạt. |
| [DevOps và quản trị truy cập](08_DevOps/README.md) | Dựng máy dùng chung với dữ liệu thử, xác minh quyền và khôi phục trước thử tải. |
| [QA và đánh giá](09_QA/README.md) | Chốt mẫu đối chứng và dữ liệu thử riêng cho từng ca. Phân công kiểm tra chéo. |

## Đợt 1 · Xây base · 15 mục

- [01 · Phân tích yêu cầu và phạm vi nghiệm thu](01_PM_BA/01_Yeu_cau.md)
- [02 · Quy tắc nghiệp vụ và phân quyền](01_PM_BA/02_Nghiep_vu.md)
- [03 · Đặc tả chức năng và truy vết yêu cầu](01_PM_BA/03_Chuc_nang.md)
- [04 · Kế hoạch phát triển và tích hợp](01_PM_BA/04_Ke_hoach.md)
- [05 · Kiến trúc hệ thống](02_Backend/05_Kien_truc.md)
- [06 · Tích hợp mã nguồn Xtreme1](02_Backend/06_Tich_hop_Xtreme1.md)
- [07 · Mô hình dữ liệu và ràng buộc](02_Backend/07_Co_so_du_lieu.md)
- [08 · Hợp đồng API](02_Backend/08_API.md)
- [09 · Dữ liệu Waymo và gói nhãn VAM](03_Data/09_Du_lieu.md)
- [10 · Hình học và hệ tọa độ](06_Geometry_HDMap/10_Hinh_hoc.md)
- [11 · Truy cập đồng thời và toàn vẹn dữ liệu](02_Backend/11_Dong_thoi.md)
- [12 · Thiết kế màn hình và tương tác](04_Frontend_2D/12_UI_UX.md)
- [17 · Dựng môi trường phát triển](00_Dung_chung/17_Moi_truong.md)
- [18 · Quy ước lập trình và tích hợp mã](00_Dung_chung/18_Quy_uoc.md)
- [21 · Kế hoạch kiểm thử](09_QA/21_Test_plan.md)

## Đợt 2 · Hoàn thiện chức năng · 7 mục

- [13 · Gán nhãn trên ảnh 2D](04_Frontend_2D/13_Editor_2D.md)
- [14 · Hộp 3D và phân đoạn điểm](05_Frontend_3D/14_Editor_3D.md)
- [15 · Biên tập bản đồ HDMap](06_Geometry_HDMap/15_HDMap.md)
- [16 · Tự động hóa và kiểm tra chất lượng](07_AI_QC/16_Tu_dong_hoa.md)
- [19 · Triển khai và vận hành](08_DevOps/19_Van_hanh.md)
- [20 · Quản lý truy cập, dữ liệu và giấy phép](08_DevOps/20_Bao_mat.md)
- [22 · Bộ ca kiểm thử và biên bản](09_QA/22_Test_cases.md)

## Đợt 3 · Đánh giá và bàn giao · 4 mục

- [23 · Đo hiệu năng, năng suất và chất lượng](09_QA/23_Danh_gia.md)
- [24 · Hướng dẫn sử dụng theo vai trò](00_Dung_chung/24_Su_dung.md)
- [25 · Khảo sát và cải tiến](09_QA/25_Khao_sat.md)
- [26 · Báo cáo kỹ thuật và kịch bản demo](00_Dung_chung/26_Bao_cao_demo.md)

## Tài liệu nền và quy ước cập nhật

- [Mockup tương tác](04_Frontend_2D/mockup/VAM_mockup.html) minh họa sáu màn hình. Đối chiếu các nút với bản build thực tế khi chạy ca thử.
- Khi thay đổi yêu cầu, đồng bộ bảng truy vết mục 03, điều kiện nghiệp vụ, mẫu API và ca kiểm tra liên quan. Mục 22 là hướng dẫn thực hiện chi tiết. Chỉ ghi đạt sau khi có bằng chứng trên bản đang xét.
- Báo cáo, minh chứng từng phase và bảng tiến độ K01–K18 nằm ở repo báo cáo riêng của nhóm. Các mã E và K trong tài liệu này trỏ tới minh chứng ở đó.
