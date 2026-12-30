# 04 · Kế hoạch phát triển và tích hợp

[Tất cả vai trò](../README.md) · [Thư mục này](README.md) · Triển khai VAM trên Xtreme1 v0.9.3 · Đợt 1

## Đầu ra từng giai đoạn

Cập nhật ngày 31/12/2026. Ngày v0.5 mới là **đề xuất, chờ Lead chốt**: lùi từ 03/01 sang 06/01/2027. Nhãn điểm 3D và HD Map chưa lưu, chưa có trình vẽ và chưa xuất được, trong khi v0.5 đòi đủ năm loại. Work Plan chỉ ghi số tuần, nên ngày của Phase 3 tính tiếp từ 10/01.

| Giai đoạn | Đầu ra phải có | Bằng chứng để đóng |
|---|---|---|
| Phase 1, tuần 1–2 | Báo cáo khảo sát dữ liệu, hệ tọa độ, công cụ. Yêu cầu hệ thống. Số đo thử ban đầu | Báo cáo nhóm và cá nhân, mã minh chứng |
| Phase 2, khung, 28–31/12, đã qua lượt kiểm tra tự động cuối | Tài khoản, dự án, giao việc, hai vòng duyệt, khóa sửa, lịch sử. Gán, xuất và nhập lại hộp 2D, mặt nạ 2D, hộp 3D. Repo riêng cho mã | K01–K18 xong, lượt kiểm tra lại không còn lỗi, máy thứ hai dựng được |
| Phase 2, bản nội bộ, 03/01 | Máy dùng chung cho 5 người. Lưu và mở lại được nhãn điểm và làn ở mức thử | Năm người mở việc của mình từ máy riêng |
| Phase 2, v0.5, 06/01 | Năm loại nhãn đi hết hai vòng duyệt, xuất và nhập lại | 21/21 ca, 5 người thật làm 30 phút, không còn lỗi nghiêm trọng |
| Phase 2, v1.0, đích 10/01 | Tự lưu, QC, nội suy, chiếu 3D lên ảnh, sửa theo track, AI gợi ý, COCO và KITTI, sao lưu | 42/42 ca A, ít nhất 7/8 ca B, bằng chứng khôi phục |
| Phase 3, tuần 5, 11–17/01 | Đo thời gian và chất lượng cả năm loại, sửa lỗi theo kết quả khảo sát | Ít nhất 3 người gán, so gán tay với có hỗ trợ theo [mục 23](../09_QA/23_Danh_gia.md) |
| Phase 3, tuần 6, 18–24/01 | Báo cáo kỹ thuật, hướng dẫn sử dụng, demo nhiều người từ xa, lộ trình tiếp theo | Người ngoài nhóm làm theo hướng dẫn chạy được, video demo |

### Lịch chi tiết 31/12 đến 10/01

| Ngày | Đầu ra cuối ngày |
|---|---|
| 31/12 | Khung đã kiểm tra lại, không còn mục hỏng. Tách repo |
| 01/01 | Mỗi người dựng được trên máy mình. Chốt hợp đồng dữ liệu của nhãn điểm và làn |
| 02/01 | Máy chung chạy. Lưu rồi mở lại được một tệp điểm và một làn. **Cổng 1, buổi tối** |
| 03/01 | Bản nội bộ cho cả nhóm thử với ba loại nhãn đã ổn |
| 04/01 | Có trình vẽ điểm và làn. Tự lưu và giữ nháp khi mất mạng |
| 05/01 | Góp ý, duyệt, xuất và nhập lại điểm và làn |
| 06/01 | Chạy 21 ca, buổi thử 5 người. **Cổng 2, buổi tối: công bố v0.5 hoặc dời** |
| 07/01 | QC, nội suy, chiếu 3D lên ảnh chạy trên cùng bản build |
| 08/01 | Mốc tích hợp 5/5 ca. **Cổng 3, 12 giờ trưa: ngừng thêm chức năng, quyết định ngày v1.0** |
| 09/01 | Chạy các ca A còn lại, tải 100 phiên, thử khôi phục |
| 10/01 | Ra v1.0 khi đủ điều kiện. Thiếu thì chuyển sang 17/01 và ghi rõ ca thiếu |

| Cổng | Điều kiện qua | Nếu không qua |
|---|---|---|
| 1 · 02/01 | Điểm và làn lưu, mở lại đúng | Dồn thêm người cho phần chậm, báo ngày mới |
| 2 · 06/01 | 21/21 ca | Không công bố v0.5 |
| 3 · 08/01 | 5/5 ca tích hợp, không còn ca A nào chưa có người làm | Dời v1.0 sang 17/01. Việc đo của tuần 5 bắt đầu với các loại đã ổn |

### Khớp với Work Plan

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

## Dựng khung trước khi phân công

Cập nhật tiến độ khung Xtreme1 và CVAT · Dùng bảng K01–K18 cho phần dựng khung. Mục này quy định các mốc chung và bài kiểm tra tích hợp.

Lead kiểm tra một luồng tối thiểu trên mã nguồn Xtreme1 v0.9.3. Chỉ phân chia đầu việc sau khi có bản chạy lại được. Các mốc v0.5 và v1.0 dùng để kiểm tra phạm vi. Việc được chia theo chức năng, mỗi chức năng một người chịu trách nhiệm và một người khác kiểm tra.

| Thứ tự | Việc phải chứng minh | Đầu ra |
|---|---|---|
| 1. Nguồn | Theo [mục 17](../00_Dung_chung/17_Moi_truong.md), xác định tag, commit nhóm, build backend và frontend | Một máy thứ hai làm lại được, không phụ thuộc image gốc tải sẵn |
| 2. Dữ liệu | Tạo bảng VAM trên bản DB thử, lấy bốn khung 40–43, gắn dataset và dataId | Khung 42 có hai xe, việc 12 và 13 cùng dùng dataId 806 |
| 3. Mở việc | Xác thực và tạo hai nhiệm vụ, vào trình vẽ theo vamTaskId. Cấp, gia hạn, thu hồi khóa trước khi ghép lưu | Cùng một việc chỉ một phiên sửa. Hai việc độc lập không giữ khóa của nhau |
| 4. Ghi và duyệt | Sửa một xe, thử mất phản hồi, trả bài hai vòng và nghiệm thu. Kiểm tra đường gốc trước khi mở máy chung | Nhật ký TC-06, TC-07, TC-11, TC-18A, TC-18B, TC-19 và bản đọc lại |
| 5. Đóng gói | Xuất, nhập lại dự án trống, kiểm tra tệp, mã vật, cờ và phiên bản | Gói mẫu đã loại dữ liệu nhạy cảm, mã build, danh sách phần chưa chạy |

## Điều kiện để chia việc

Kiểm thử từng phần ngay khi nó chạy được. Ưu tiên xác minh hợp đồng dữ liệu giữa khung 2D và 3D. Ghi rõ thành phần nào đã dùng lại, thành phần nào còn giả lập, quyền dữ liệu và các ca bị chặn. Chỉ mở máy chung sau khi kiểm tra tài khoản, cổng mạng và quyền đọc tệp. Chưa hoàn thành đủ 21 ca thì chưa công bố v0.5.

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

## Mốc tích hợp tuần 2

Sau khi có khung hoạt động, kiểm tra lần lượt bốn chức năng dưới đây. Để công bố đạt mốc tích hợp, cả năm ca phải qua trên cùng bản build. Các ca vẫn nằm trong bộ 50 ca, mỗi mã chỉ tính một lần.

| Thứ tự | Lý do và cách kiểm tra | Ca |
|---|---|---|
| 1. FR-22 · Tự lưu | Khôi phục nháp và gửi lại an toàn trước khi thêm thao tác tự động | TC-26 |
| 2. FR-19 · QC | Có đối chứng sạch và lỗi cài sẵn để phát hiện sai sót khi sinh thêm nhãn | TC-25 |
| 3. FR-24 · Nội suy | Giảm thao tác lặp. Kiểm tra dấu xóa, thời gian, hướng và khoảng vắng mặt trước khi chạy theo lô | TC-28, TC-29 |
| 4. FR-18 · Chiếu lên ảnh | Kiểm tra chéo ảnh và điểm, đặc biệt khi camera lệch thời gian với LiDAR | TC-24 |

Sau năm ca này, hoàn thiện các ca A còn thiếu và đủ ca B theo mục 21. Ví dụ FR-29 gắn với TC-34 mức A, nếu lùi sẽ chặn v1.0. FR-33 và FR-35 lần lượt gắn với TC-38 và TC-40 mức B, lùi cả hai thì tối đa chỉ đạt 6/8. Ngày 10/01 là đích dự kiến. Nếu thiếu ca, ghi rõ phần thiếu và dời ngày phát hành. Không xóa yêu cầu khỏi mẫu số.

<a id="diem-hdmap"></a>

## Phạm vi 3D segment và HD Map

Lead chốt ngày 30/12/2026. Chưa viết mã. Mỗi loại giao cho một thành viên. Máy chủ hiện còn từ chối lưu cả hai loại nhãn này.

| Đợt | 3D segment | HD Map |
|---|---|---|
| v0.5 | Lưu một tệp cho mỗi khung, có chỗ cho mọi điểm. Chỉ yêu cầu gán vật thể: xe, người đi bộ, xe đạp có người đi, biển báo | Tim làn, vạch, mép đường. Nạp bản đồ từ Waymo v1 rồi sửa, vẫn vẽ mới được |
| Đợt sau, bước 1 | Mặt đường, nhà, cây cùng công cụ gán nhanh: tự tách mặt đường, chép nhãn vật đứng yên sang khung khác. Chỉ thử vài khung mẫu trước | — |
| Đợt sau, bước 2 | Mở rộng ra cả đoạn khi thời gian đo trên khung mẫu chấp nhận được | Vạch qua đường, gờ giảm tốc, biển dừng |

Đợt sau chỉ bắt đầu khi v0.5 đạt. Ngày làm được chốt sau khi có thời gian đo thực tế.

**Việc của v0.5, theo thứ tự**

1. Thêm mã số lớp cho tệp điểm, mở lớp người đi bộ, xe đạp có người đi, biển báo cho `points3d`, thêm lớp `road_edge`. TC-16 cần ít nhất hai lớp, danh mục hiện chỉ cho gán điểm với xe.
2. Lưu và đọc tệp điểm theo [mục 09](../03_Data/09_Du_lieu.md#tep-diem), giữ phiên bản và góp ý theo từng vật.
3. Lưu làn, vạch, mép đường và quan hệ làn theo [mục 15](../06_Geometry_HDMap/15_HDMap.md). Lớp bản đồ không cần ánh xạ sang lớp Xtreme1.
4. Nạp bản đồ Waymo v1 cho đoạn đã có gói v2 cùng mã đoạn. Lưu `map_pose_offset` của từng khung.
5. Xuất, nhập lại cả hai loại, rồi chạy TC-12, TC-16, TC-17. TC-37 thuộc mốc v1.0 nhưng dùng được ngay bản đồ vừa nạp.

**Dữ liệu đã kiểm tra ngày 30/12/2026.** Ba đoạn đang có gói VAM đều có tệp Waymo v1 cùng mã đoạn, cùng thời điểm khung và cùng tư thế xe. Cả ba có bản đồ ở khung đầu, quan hệ làn hai chiều khớp hết.

| Đoạn | Làn | Vạch | Mép đường | Vạch qua đường | Gờ giảm tốc | Biển dừng |
|---|---:|---:|---:|---:|---:|---:|
| 10017090168044687777 | 73 | 7 | 31 | 2 | 2 | 7 |
| 10023947602400723454 | 73 | 27 | 17 | 11 | 0 | 0 |
| 1005081002024129653 | 157 | 15 | 38 | 0 | 0 | 3 |

Khi làm đợt sau, dùng khung mẫu có đáp án của Waymo. Ba đoạn trên lần lượt có 30, 20 và 30 khung đã gán nhãn điểm, chỉ cho LiDAR nóc. Mặt đường, nhà và cây chiếm khoảng 72–87% số điểm đã gán trong khung đầu tiên có nhãn của mỗi đoạn.

## Nếu chậm tiến độ

Ưu tiên giữ khả năng lưu, mở lại, chống sai quyền và trả bài. Có thể thử chọn điểm trong hộp trước, dùng đa giác thay cọ hoặc sửa làn có sẵn. Nếu chưa tạo được lỗ trên mặt nạ thì TC-14 vẫn còn thiếu. Không hạ tiêu chí để công bố đạt. Ghi mục lùi, tác động, hạn dự kiến và người xác nhận vào biên bản.
