# 04 · Phạm vi và cách ghép

[Mục lục](../README.md)

Trang này ghi phạm vi tích hợp, thứ tự ghép mã và kịch bản kiểm tra chung. Kết quả cần có là đủ chức năng ở [mục 03](03_Chuc_nang.md), ghép thành một sản phẩm và chạy trên máy chung. Việc của từng người do Lead giao riêng.

## Cách ghép mỗi ngày

- Mỗi PR qua một người xem chéo, rồi Lead kiểm tra cuối cùng. Đạt thì Lead gộp ngay trong ngày.
- Sau lần gộp cuối ngày, Lead chạy các bài thử rồi cập nhật máy chung. Một người chạy trọn luồng gán, nộp, duyệt hai vòng, xuất trên máy đó. Luồng hỏng thì sửa trước mọi việc mới của ngày hôm sau.
- Chạy ca thử ở [mục 22](../09_QA/22_Test_cases.md) ngay ngày chức năng được gộp.

## Khớp với Work Plan

| Work Plan yêu cầu | Đầu ra của VAM |
|---|---|
| Luồng frontend và backend tối thiểu | Khung đã dựng |
| Máy chủ tập trung, truy cập từ xa, dữ liệu dùng chung | Máy chung, TC-19, TC-20 |
| Nội suy, xử lý hàng loạt, sửa nhiều nhãn | FR-24, FR-25 |
| Phím tắt sửa được | FR-33 |
| Tích hợp hiệu chuẩn, ego-pose | FR-18, nội suy trong hệ thế giới |
| AI hỗ trợ, tự lan nhãn | FR-26 đến FR-31 |
| QC tự động theo kích thước, hướng, ID | FR-19 |
| Đánh giá tốc độ và chất lượng năm loại | [Mục 23](../09_QA/23_Danh_gia.md) |
| Demo nhiều người, báo cáo kỹ thuật | [Mục 26](../00_Dung_chung/26_Bao_cao_demo.md) |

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

Lead chốt cách lưu ngày 30/12/2026 và mở rộng phạm vi ngày 31/12/2026: làm đủ mọi lớp. Phần nền đã có trong `main`. Việc hai loại này mở được để xem, máy chủ còn từ chối lưu cho tới khi khu A và B viết xong.

| Loại | Phải gán được | Cách lưu |
|---|---|---|
| 3D segment | Xe, người đi bộ, xe đạp có người đi, biển báo, mặt đường, nhà, cây | Một tệp cho mỗi khung, có chỗ cho mọi điểm, theo [mục 09](../03_Data/09_Du_lieu.md#tep-diem) |
| HD Map | Tim làn, vạch, mép đường, vạch qua đường, gờ giảm tốc, biển dừng | Theo đoạn trong hệ thế giới, theo [mục 15](../06_Geometry_HDMap/15_HDMap.md). Nạp từ Waymo v1 rồi sửa, vẫn vẽ mới được |

**Việc theo thứ tự**

1. Đã xong: mã số lớp, lớp bản đồ và [chỗ gọi sang tệp của khu A, B](../00_Dung_chung/18_Quy_uoc.md#mo-duong).
2. Khu A: lưu và đọc tệp điểm, giữ phiên bản và góp ý theo từng vật.
3. Khu B: lưu làn, vạch, mép đường và quan hệ làn, rồi tới ba loại còn lại. Khu B làm bước này song song với khu A ở bước 2.
4. Nạp bản đồ Waymo v1 cho đoạn đã có gói v2 cùng mã đoạn. Lưu `map_pose_offset` của từng khung.
5. Khu A và khu B viết phần xuất, nhập lại loại nhãn mình giữ, rồi mới bật `isReady` theo [mục 18](../00_Dung_chung/18_Quy_uoc.md#mo-duong). Sau đó chạy TC-12, TC-16, TC-17, TC-37.

**Dữ liệu đã kiểm tra ngày 30/12/2026.** Ba đoạn đang có gói VAM đều có tệp Waymo v1 cùng mã đoạn, cùng thời điểm khung và cùng tư thế xe. Cả ba có bản đồ ở khung đầu, quan hệ làn hai chiều khớp hết.

| Đoạn | Làn | Vạch | Mép đường | Vạch qua đường | Gờ giảm tốc | Biển dừng |
|---|---:|---:|---:|---:|---:|---:|
| 10017090168044687777 | 73 | 7 | 31 | 2 | 2 | 7 |
| 10023947602400723454 | 73 | 27 | 17 | 11 | 0 | 0 |
| 1005081002024129653 | 157 | 15 | 38 | 0 | 0 | 3 |

Ba đoạn trên lần lượt có 30, 20 và 30 khung đã gán nhãn điểm, chỉ cho LiDAR nóc. Dùng các khung này làm đáp án khi đo công cụ tách mặt đường và gán nhanh. Mặt đường, nhà và cây chiếm khoảng 72–87% số điểm đã gán trong khung đầu tiên có nhãn của mỗi đoạn.
