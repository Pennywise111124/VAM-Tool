# 21 · Kế hoạch kiểm thử

[Tất cả vai trò](../README.md) · [Thư mục này](README.md) · Triển khai VAM trên Xtreme1 v0.9.3 · Đợt 1

## Phạm vi và mẫu

[Bộ ca thử](22_Test_cases.md) có 49 mã gốc. TC-18A và TC-18B thay thế một ca TC-18, nên thực thi 50 ca gồm 42 ca A và 8 ca B. TC-19 kiểm tra cả quyền chỉ xem trên cùng nhiệm vụ và khả năng lưu đồng thời ở hai nhiệm vụ độc lập dùng chung dữ liệu. Hai ca 18 đều phải đạt mới tính nhóm TC-18 đạt. [22 · Bộ ca kiểm thử và biên bản](22_Test_cases.md) mở rộng từng ca và tách tình huống TC-06 trong cùng mã. Mức A bắt buộc, mức B được tính theo tỷ lệ. Không tính ca chưa chạy là đạt.

| Tầng thử | Chuẩn bị | Kiểm tra ở bước nào |
|---|---|---|
| Đơn vị | Điểm và phép đổi biết trước, các chuyển trạng thái [02 · Quy tắc nghiệp vụ và phân quyền](../01_PM_BA/02_Nghiep_vu.md) | Mỗi lần sửa công thức hoặc quy tắc |
| Tích hợp | Dự án thử, 4 vai, người ngoài dự án, tác vụ đã duyệt | Khi thay đổi API, quyền, lưu hoặc migration |
| Trình duyệt | Hai thiết bị, hai phiên độc lập, 5 nhiệm vụ mẫu | Trước khi ghép và mỗi tối, thử cả tải lại và đổi vai |
| Năng suất | Bộ khung có đáp án và người chấm độc lập | Khi ổn định giao diện và trong Phase 3 theo [23 · Đo hiệu năng, năng suất và chất lượng](23_Danh_gia.md) |
| Hạ tầng | Môi trường thử tách biệt có bản sao lưu | Trước phát hành, tải tăng dần và khôi phục trên máy thử |

## Điều kiện riêng của bản tích hợp Xtreme1

| Mã ca | Việc phải làm trên ứng dụng thật | Minh chứng tối thiểu |
|---|---|---|
| TC-01, TC-02 | Kiểm tra phiên và quyền trên cả route gốc và VAM, kể cả truy cập tệp | Vai, trạng thái phiên, mã phản hồi và request_id đã loại bí mật |
| TC-07 | Thử ghi lại sau nghiệm thu từ cả hai trình vẽ, đường lưu gốc và import | Mã băm trước và sau, nhật ký từ chối, trạng thái snapshot |
| TC-11 | Lưu một trong hai vật cùng khung ở image-tool và pc-tool. Thử thêm đổi phân loại của khung trên bản sao | Mã và phiên bản từng vật trước, sau. Không mất nhãn khi đổi phân loại |
| TC-12 | Xuất qua VAM và nhập sang dự án trống, ánh xạ lại mã dữ liệu nguồn | Báo cáo đối chiếu đủ 5 loại, dấu xóa, cờ, quaternion và quan hệ làn |
| TC-18A, TC-18B | Thực hiện qua Nginx trên bản build từ mã nhóm | Tách riêng hai tập 20 lượt. Đối chiếu mã 423, 409 và số sự kiện |

Ghi kết quả vào các mã đã có ở mục 22. Không cộng thêm ca chỉ vì đã thử trên nhiều đường dẫn.

## Thứ tự chạy

1. Chốt phiên bản ứng dụng, danh mục lớp, dữ liệu và quyền. Ghi số khung, số nhãn kỳ vọng, băm tệp và cấu hình. Dùng bản sao cho thao tác xóa và nhập lại.
2. Chạy đăng nhập, phân quyền, nạp và một luồng hộp ảnh. Dừng các ca phụ thuộc nếu bước nền chưa hoạt động, ghi lý do bị chặn.
3. Chạy TC-01 đến TC-20 cho v0.5, gồm cả TC-18A và TC-18B. TC-12 dùng chế độ gán tay, TC-15 phải giữ độ nghiêng của hộp 3D. Mỗi loại nhãn phải trả về một lần tại mỗi vòng, kiểm tra lại sau khi khởi động lại. Thử ghi thông qua API, tệp nhập và công việc nền.
4. Chạy TC-21 đến TC-42 cho mở rộng (TC-29 kiểm tra lại dấu xóa khi đã bật nội suy), TC-43 đến TC-49 cho vận hành. Sau khi sửa lỗi, chạy lại ca lỗi và các ca liên quan. Đối chiếu số lần kiểm và liên kết bằng chứng.
5. Người kiểm thử khác người viết phần đang xét. Ghi rõ hiện tượng, cách tái hiện, kết quả mong đợi và thực tế, ảnh hoặc log đã loại dữ liệu nhạy cảm.

## Cách tính kết quả

Sao chép [phiếu nghiệm thu](Mau_nghiem_thu.csv) vào minh chứng Phase 2 theo từng phiên bản. Lọc cột “Mốc đầu tiên” bằng v0.5 để chạy 21 ca. Với v1.0, bỏ lọc và kiểm lại cả 50 ca trên bản bàn giao. Mỗi dòng tương ứng một mã thực thi. Cột tiêu chí là tóm tắt, phải chạy đủ các nhánh ở mục 22. Lưu chi tiết từng lần lặp trong tệp riêng theo mã ca và liên kết vào dòng tương ứng.

| Kết quả | Khi nào ghi | Cách tính |
|---|---|---|
| Chưa chạy | Chưa bắt đầu | Giữ trong mẫu số |
| Bị chặn | Thiếu dữ liệu, quyền hoặc phụ thuộc. Ghi rõ người tháo gỡ | Giữ trong mẫu số |
| Không đạt | Có ít nhất một nhánh sai | Ghi mã lỗi và minh chứng |
| Đạt | Đủ mọi nhánh, số lượt và minh chứng của bản đang xét | Cộng một lần vào tử số |

Ví dụ giả định, TC-18A đạt 20/20 nhưng TC-18B đạt 19/20 thì chỉ một trong hai ca đạt. Dù các ca khác đều đạt, v0.5 chỉ có 20/21. Với v1.0, 6/8 ca B là 75%, còn 7/8 là 87,5%. Không làm tròn 6/8 thành đạt hay loại ca bị chặn khỏi mẫu số. Giữ biên bản cũ khi thử lại.

## Cách chấm mốc tích hợp tuần 2

Mốc kỹ thuật kiểm tra FR-22, FR-19, FR-24 và FR-18 bằng TC-26, TC-25, TC-28, TC-29 và TC-24. Cần 5/5 ca trên cùng bản build. Không chấm thêm dòng CSV. Chạy tiếp các ca còn lại. Dời ngày v1.0 nếu thiếu điều kiện, kể cả khi mốc kỹ thuật đã đạt.

## Điều kiện ra bản

| Mốc | Điều kiện |
|---|---|
| v0.5 | 21/21 ca tuần đầu đạt trong 20 nhóm, đủ năm loại và không còn lỗi nghiêm trọng |
| v1.0 | 42/42 ca A, ít nhất 7/8 ca B để đạt mức 80%, không còn lỗi nghiêm trọng hoặc lớn, có bằng chứng khôi phục |
| Báo cáo cuối | Có kết quả từng loại, cấu hình, số mẫu, giới hạn, bảng lỗi còn lại và người xác nhận |

Mất dữ liệu hoặc sai quyền thì dừng luồng bị ảnh hưởng, giữ log, tách dữ liệu tái hiện, xác minh lại bản tốt cuối cùng. Một lỗi khiến chức năng chính không dùng được xếp mức lớn. Lỗi có cách vòng ghi rõ cách làm tạm và thời hạn. Tách kết quả kiểm thử phần mềm khỏi kết quả mô phỏng Phase 1.
