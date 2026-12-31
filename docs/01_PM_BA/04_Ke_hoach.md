# 04 · Kế hoạch phát triển và tích hợp

[Tất cả vai trò](../README.md) · [Thư mục này](README.md)

Hết thứ Tư 06/01/2027, nhóm có một bản VAM hoàn chỉnh: đủ mọi chức năng ở [mục 03](03_Chuc_nang.md), ghép thành một sản phẩm và chạy trên máy chung. Danh sách việc từng ngày và tên người nhận nằm trong kế hoạch của nhóm ở repo báo cáo. Trang này giữ phần ai cũng cần biết: mốc, đầu ra và cách ghép.

## Đầu ra từng giai đoạn

| Giai đoạn | Chức năng phải có | Bằng chứng để đóng |
|---|---|---|
| Phase 1, tuần 1–2, đã xong | Khảo sát dữ liệu, hệ tọa độ, công cụ. Yêu cầu hệ thống | Báo cáo nhóm và cá nhân, mã minh chứng |
| Phase 2, khung, đã xong 31/12 | Tài khoản, dự án, giao việc, hai vòng duyệt, khóa sửa, lịch sử. Gán, xuất và nhập lại hình 2D, mặt nạ, hộp 3D | K01–K18 |
| Phase 2, nền, tới hết 01/01 | VAM chạy trên năm máy và một máy chung. Nhãn điểm và bản đồ lưu được, vẽ được nét đầu tiên. Tự lưu, giữ nháp. AI đưa nháp vào việc. COCO | Năm người cùng lưu từ năm máy. Vẽ điểm và làn, lưu, mở lại |
| Phase 2, v0.5, tới hết 03/01 | Trình vẽ điểm và bản đồ đầy đủ. Sửa cả track, xem nhiều khung. SAM 2.1, SAM 3, lan mặt nạ. QC. Chiếu đúng lên ảnh | Năm loại nhãn đi hết hai vòng duyệt, xuất và nhập sang dự án trống. 21/21 ca của v0.5 |
| Phase 2, đủ chức năng, 05/01 | Mọi chức năng còn lại ở mục 03 | AI ra nháp, người nhận và sửa, QC báo lỗi, duyệt, xuất. Ghép xong thì ngừng thêm chức năng |
| Phase 2, v1.0, 06/01 | Bản hoàn chỉnh, phiếu kết quả 50 ca, hướng dẫn cài và dùng | 42/42 ca A, ít nhất 7/8 ca B, năm người gán cùng lúc 30 phút, Lead xác nhận |
| Phase 3, tuần 5, 11–17/01 | Đo thời gian và chất lượng cả năm loại, sửa theo kết quả khảo sát | Ít nhất 3 người gán, so gán tay với có hỗ trợ theo [mục 23](../09_QA/23_Danh_gia.md) |
| Phase 3, tuần 6, 18–24/01 | Báo cáo kỹ thuật, hướng dẫn sử dụng, demo nhiều người từ xa | Người ngoài nhóm làm theo hướng dẫn chạy được, video demo |

## Lịch theo khu

Mỗi khu một người nhận. Tệp của từng khu ở [mục 18](../00_Dung_chung/18_Quy_uoc.md#khu).

| Ngày | A · Điểm 3D | B · HD Map, hình học | C · Tăng tốc gán tay | D · Dữ liệu, AI | E · Khung chung, QC |
|---|---|---|---|---|---|
| 31/12 | Lưu, mở lại tệp điểm | Đọc bản đồ Waymo. Lưu, mở lại làn, vạch, mép đường | Hộp 2D bằng bốn điểm mép. Tự lưu trang 2D | Máy chung. Dịch vụ SAM 2.1 | Mở chỗ cho hai loại nhãn mới. Nút nhập gói |
| 01/01 | Vẽ điểm: khoanh vùng, cọ, lấy điểm trong hộp 3D | Vẽ làn, vạch, mép đường | Tự lưu trang mặt nạ và 3D, so hai bản. Kích thước theo lớp | Nháp AI, tìm vật trên ảnh. COCO | Nguồn nhãn, thời gian thao tác. Đổi mật khẩu lần đầu |
| 02/01 | Ẩn, khóa điểm. Gợi ý từ hộp 3D. Duyệt, xuất, nhập | Tách, nối làn. Vạch qua đường, gờ giảm tốc, biển dừng. Duyệt, xuất, nhập | Sửa cả track. Vật đứng yên, vật chạy đều. Chọn nhiều vật | Khoanh vùng bằng điểm bấm. Tìm hộp 3D | QC. Lọc theo nguồn, tô màu theo trạng thái duyệt |
| 03/01 | Tách mặt đường, bấm một cụm, hạ đáy hộp, lọc điểm | Chiếu có bù chuyển động. Hộp 2D nháp từ hộp 3D | Một vật trên nhiều khung. Đổi phím tắt | SAM 3. Lan mặt nạ | Ghép năm loại nhãn. Lấy mẫu vòng 2. Lưới ảnh nhỏ |
| 04/01 | Chép nhãn điểm vật đứng yên. Gộp điểm nhiều khung. Gợi ý điểm từ khung 2D | Bắt dính, làn chưa nối, đường song song. Gợi ý vạch. Tia nhìn. Tự xoay đầu xe | Chế độ tập trung. Nội suy đa giác, mặt nạ. Bỏ mốc thừa. Điền thuộc tính bằng bàn phím | Khung 2D ra hộp 3D. Theo dõi vật trên ảnh | Nối track hai việc kề nhau. Bảng lỗi hay gặp. Thuộc tính bắt buộc, khung hỏng |
| 05/01, chức năng cuối | Theo dõi vật trong đám mây điểm. Tag ở trang mặt nạ và 3D | KITTI. Thước đo | Khung xương, xoay ảnh khi xem, bắt điểm giữa cạnh | Sao lưu, khôi phục. Tải 100 phiên | Chọn cảnh khó, hướng dẫn trong trang vẽ. Ghép PR cuối |
| 05/01, sau khi ghép hết | Chạy ca của khu B | Chạy ca của khu E | Cài máy mới chỉ theo tài liệu. Chạy ca của khu D | Đo độ đúng của AI. Chạy ca của khu A | Chạy ca của khu C, xếp thứ tự sửa lỗi |
| 06/01 | Gán cùng lúc 30 phút, lần chính thức. Sửa lỗi | Như khu A | Như khu A | Như khu A | Kiểm tra cuối, ra bản |

## Cách ghép mỗi ngày

- Mỗi PR qua một người xem chéo, rồi Lead kiểm tra cuối cùng. Đạt thì Lead gộp ngay trong ngày.
- Sau lần gộp cuối ngày, khu D cập nhật máy chung. Một người chạy trọn luồng gán, nộp, duyệt hai vòng, xuất trên máy đó. Luồng hỏng thì sửa trước mọi việc mới của ngày hôm sau.
- Ngày 03/01 năm người gán cùng lúc 30 phút lần đầu để chấm TC-20 cho v0.5. Ngày 06/01 chạy lại trên bản bàn giao.
- Chạy ca thử ở [mục 22](../09_QA/22_Test_cases.md) ngay ngày chức năng được gộp.

## Khớp với Work Plan

| Work Plan yêu cầu | Đầu ra của VAM | Mốc |
|---|---|---|
| Luồng frontend và backend tối thiểu | Khung đã dựng | 31/12 |
| Máy chủ tập trung, truy cập từ xa, dữ liệu dùng chung | Máy chung, TC-19, TC-20 | v0.5 |
| Nội suy, xử lý hàng loạt, sửa nhiều nhãn | FR-24, FR-25 | v1.0 |
| Phím tắt sửa được | FR-33 | v1.0 |
| Tích hợp hiệu chuẩn, ego-pose | FR-18, nội suy trong hệ thế giới | v1.0 |
| AI hỗ trợ, tự lan nhãn | FR-26 đến FR-31 | v1.0 |
| QC tự động theo kích thước, hướng, ID | FR-19 | v1.0 |
| Đánh giá tốc độ và chất lượng năm loại | Mục 23 và mục 25 | Phase 3, tuần 5 |
| Demo nhiều người, báo cáo kỹ thuật | Mục 26 | Phase 3, tuần 6 |

<a id="xe-17"></a>

## Bài ghép đầu tiên · Xe 17

Trước khi thử đủ năm loại, dùng một đoạn giả lập có các khung 40–43. Thống nhất thời điểm khung 40, 41, 42 lần lượt là 0, 100.000, 200.000 micro giây so với đầu mẫu. Các mốc tuyệt đối trong tệp phải giữ cùng khoảng cách. Mục tiêu là để mỗi vai có thể tự phát hiện bước đầu tiên làm sai dữ liệu.

| Bước | Người thực hiện | Bằng chứng để đối chiếu |
|---|---|---|
| 1. Nạp và giao | Data, Backend | Năm việc 12–16 tương ứng hộp ảnh, mặt nạ, hộp 3D, điểm và làn theo [mục 09](../03_Data/09_Du_lieu.md). Không dùng mã việc làm mã vật |
| 2. Mở và lưu | Frontend 2D, Backend | Việc 12 có nhãn a17. Khi thử sửa ở [mục 08](../02_Backend/08_API.md), nhiệm vụ tăng 8 → 9, nhãn tăng 5 → 6. Tải lại ở máy khác và kiểm tra x=100 tại khung 42 |
| 3. Kiểm tra khoảng trống | Frontend 2D và 3D | Ở chế độ gán tay, cả hai vùng đều trống tại 41. Vẽ và xóa riêng 41 trong mỗi nhiệm vụ. Kiểm tra hai danh sách loại độc lập |
| 4. Thử trả bài | QA, Backend | Dùng bản sao có lỗi chủ động. Duyệt 2 trả bài, người gán trả lời, duyệt 1 chuyển tiếp rồi duyệt 2 đóng lỗi. Lưu chuỗi sự kiện TC-06 |
| 5. Bàn giao | Data, QA | Nghiệm thu từng nhiệm vụ và nhập lại vào dự án trống. So mã nguồn, mốc hình, mặt nạ, chỉ số điểm và quan hệ làn. Chạy thêm ca âm tính với một tham chiếu sai |

Mỗi phép thử phá dữ liệu, đổi chế độ hoặc thử xung đột dùng bản sao riêng. Ví dụ nhãn điểm ba chỉ số ở mục 09 minh họa định dạng. TC-16 cần đủ 1.000 điểm. Mẫu làn đơn cũng cần mở rộng theo TC-17.

<a id="diem-hdmap"></a>

## Phạm vi 3D segment và HD Map

Lead chốt cách lưu ngày 30/12/2026 và mở rộng phạm vi ngày 31/12/2026: làm đủ mọi lớp trước 06/01. Tới sáng 31/12, máy chủ còn từ chối lưu cả hai loại.

| Loại | Phải gán được | Cách lưu |
|---|---|---|
| 3D segment | Xe, người đi bộ, xe đạp có người đi, biển báo, mặt đường, nhà, cây | Một tệp cho mỗi khung, có chỗ cho mọi điểm, theo [mục 09](../03_Data/09_Du_lieu.md#tep-diem) |
| HD Map | Tim làn, vạch, mép đường, vạch qua đường, gờ giảm tốc, biển dừng | Theo đoạn trong hệ thế giới, theo [mục 15](../06_Geometry_HDMap/15_HDMap.md). Nạp từ Waymo v1 rồi sửa, vẫn vẽ mới được |

**Việc theo thứ tự**

1. Gộp [PR mở đường](../00_Dung_chung/18_Quy_uoc.md#mo-duong): mã số lớp, lớp bản đồ và chỗ gọi sang tệp của khu A, B.
2. Lưu và đọc tệp điểm, giữ phiên bản và góp ý theo từng vật.
3. Lưu làn, vạch, mép đường và quan hệ làn, rồi tới ba loại còn lại.
4. Nạp bản đồ Waymo v1 cho đoạn đã có gói v2 cùng mã đoạn. Lưu `map_pose_offset` của từng khung.
5. Xuất, nhập lại cả hai loại, rồi chạy TC-12, TC-16, TC-17, TC-37.

**Dữ liệu đã kiểm tra ngày 30/12/2026.** Ba đoạn đang có gói VAM đều có tệp Waymo v1 cùng mã đoạn, cùng thời điểm khung và cùng tư thế xe. Cả ba có bản đồ ở khung đầu, quan hệ làn hai chiều khớp hết.

| Đoạn | Làn | Vạch | Mép đường | Vạch qua đường | Gờ giảm tốc | Biển dừng |
|---|---:|---:|---:|---:|---:|---:|
| 10017090168044687777 | 73 | 7 | 31 | 2 | 2 | 7 |
| 10023947602400723454 | 73 | 27 | 17 | 11 | 0 | 0 |
| 1005081002024129653 | 157 | 15 | 38 | 0 | 0 | 3 |

Ba đoạn trên lần lượt có 30, 20 và 30 khung đã gán nhãn điểm, chỉ cho LiDAR nóc. Dùng các khung này làm đáp án khi đo công cụ tách mặt đường và gán nhanh. Mặt đường, nhà và cây chiếm khoảng 72–87% số điểm đã gán trong khung đầu tiên có nhãn của mỗi đoạn.
