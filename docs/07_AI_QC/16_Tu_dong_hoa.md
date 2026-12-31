# 16 · Tự động hóa và kiểm tra chất lượng

[Tất cả vai trò](../README.md) · [Thư mục này](README.md)

**Quy tắc chung.** Giữ gợi ý trong vùng nháp theo task, phiên bản đầu vào, thuật toán và tham số. Người gán có thể nhận từng vật, sửa, bỏ hoặc hủy cả đợt. Kiểm tra lại khóa và phiên bản khi nhận. Nếu người khác đã sửa, đánh dấu gợi ý cũ. Không để gợi ý chưa nhận xuất hiện trong bản xuất.

**Hiện trạng ngày 31/12/2026.** Đã có căn hộp khi kéo, nội suy hộp 2D và 3D, đánh dấu bị che, ra khỏi cảnh, tô màu theo độ cao và cường độ. Chưa có QC, gợi ý AI trong việc VAM, sửa kích thước cả track, đổi phím, ghi nguồn và thời gian. Bài thử TC tương ứng chưa chấm chính thức.

## Căn hộp trong pc-tool

Kiểm tra [AIBox của v0.9.3](https://github.com/xtreme1-io/xtreme1/tree/v0.9.3/frontend/pc-tool/src/packages/pc-editor/utils/AIBox) ngay trong công cụ gốc. Chức năng đã bật, còn phải so với nhãn đối chứng theo FR-23.

E15 thử thuật toán riêng ở commit 810f7b2 với vùng kéo mô phỏng. Trên 25 mẫu xe có từ 100 điểm, IoU mặt bằng trung vị là 0,82 và IoU 3D là 0,66. Với 10 xe dưới 100 điểm, hai số giảm còn 0,48 và 0,39. Báo riêng từng nhóm. Đây là dữ liệu chọn ca thử, chưa phải kết quả TC-27 của bản tích hợp.

## Chức năng và điều kiện dừng

| FR | Luồng xử lý | Kiểm tra trước khi nhận |
|---|---|---|
| 18, 27, 31 | Chiếu hộp 3D qua camera theo [10 · Hình học và hệ tọa độ](../06_Geometry_HDMap/10_Hinh_hoc.md). Chiều ngược cần điểm LiDAR trong vùng ảnh, tách nền và ước lượng hộp nháp | Chỉ một khung 2D không xác định duy nhất độ sâu. Thiếu điểm thì cho gán tay. TC-32 yêu cầu 12/20 xe đạt độ khớp 0,70 |
| 23, 37 | Khoanh cụm điểm, lọc nền, gợi ý hướng và kích thước rồi hạ đáy | Cho chỉnh khi ở dốc. So với mẫu 25 xe ở TC-27 và 20 xe ở TC-42 |
| 24, 36, 38 | Nội suy hộp ảnh theo pixel cùng camera. Với hộp 3D, nội suy tâm và quaternion trong hệ thế giới theo [mục 10](../06_Geometry_HDMap/10_Hinh_hoc.md). Chép sang khung tiếp bằng vận tốc khi có mốc hợp lệ | Bỏ qua khung đã xóa riêng, kể cả khi xử lý cả lô. Giữ ID và khung chính. Bị che vẫn giữ hộp. Dừng tại outside=true đến mốc tái xuất hiện, không ghi đè khung sửa tay |
| 25 | Xem trước danh sách khung thay đổi lớp hoặc kích thước | Báo số thêm, sửa, bỏ qua. Nhận và hoàn tác theo cả lô 100 khung ở TC-30 |
| 26, 28, 29 | Tìm vật theo đoạn, dùng điểm bấm để khoanh vùng, lan mặt nạ tới khung kế | Dừng khi mất dấu, gặp nhãn tay hoặc diện tích đổi trên 50% trong cấu hình thử. Mô hình tắt thì báo rõ |
| 30, 32 | Gợi ý điểm từ hộp và kiểm tra quan hệ làn | Xem lại vùng chọn từ góc khác. Cạnh gần không mặc định được nối |
| 33–35 | Tùy chỉnh phím, ghi nguồn và thời gian, đồng bộ vật đang chọn ở các góc | Không kích hoạt khi nhập văn bản. Khôi phục góc nhìn khi thoát tập trung |

Nguồn gợi ý lưu riêng với trạng thái đã nhận. Khi sửa gợi ý AI, giữ nguồn `ai_edited` và phiên bản mô hình. Ghi cả thời gian chờ, sửa, duyệt và hủy để đo công bằng. Trường hợp lỗi giữa lô phải cho xem phần chưa xử lý và thử lại mà không nhân đôi vật.

## Từ nháp của mô hình tới nhãn

1. Trình vẽ gửi yêu cầu kèm `task_id`, `input_rev` và khung. Lần chạy dài trả `job_id`, theo dõi ở `GET /jobs/{j}`, lưu trong `vam_background_job`.
2. Kết quả là danh sách nháp, mỗi nháp có mã, `kind`, lớp, khung, `data`, điểm tin cậy và `model_version`. Nháp nằm ngoài nhãn và ngoài hàng đợi tự lưu, nên không vào bản xuất.
3. Người gán nhận nháp thì trình vẽ gửi PATCH bình thường với `source=ai`. Sửa trước hoặc sau khi nhận thì nguồn là `ai_edited`. Không thêm đường lưu riêng cho AI.
4. Nhãn tay ở khung đích luôn được giữ. Nháp có `input_rev` cũ hơn việc đang mở thì hiện là nháp cũ, phải xem lại từng cái.

SAM 2.1, SAM 3 và mô hình tìm vật trả cùng dạng nháp này, nên đổi mô hình không phải sửa trình vẽ.

## FR-34 · Ghi nguồn và tính thời gian

- `manual` là nhãn vẽ tay. `interpolated` là hình do nội suy. `ai` là gợi ý đã nhận nguyên dạng. `ai_edited` là gợi ý đã được người gán sửa. Lưu phiên bản mô hình cho hai nguồn AI. Dữ liệu ngoại nhập chưa rõ nguồn cần giữ thông tin gốc và tách khỏi bốn nhóm đo.
- Nguồn ở mức track ghi cách tạo ban đầu. Với track có nhiều cách tạo, đối chiếu theo nhãn và khung trong lịch sử. Khung nội suy chưa xác nhận chỉ là kết quả tính. Không tăng số mốc để ghi nhận thống kê. Khi người dùng sửa, ghi nguồn trước và sau trong sự kiện.
- Tính `active_ms` từ khi bắt đầu thao tác tới khi kết thúc chỉnh sửa, trừ các khoảng dừng, chờ và mất tiêu điểm đã ghi. Gộp các khoảng chồng nhau. Khi một lệnh áp dụng cho nhiều nhãn, chia đều thời gian thao tác lô cho các nhãn bị thay đổi và giữ tổng để so lại. Không tính lại khi gửi lại cùng `client_op`.
- Cộng thời gian theo nhãn đã nghiệm thu rồi tính trung vị từng nguồn riêng. Tách phần người gán, phần duyệt, thời gian chờ và công đã bỏ. Với các giá trị 2, 6, 4 giây, trung vị là 4 giây. Với 2 và 6 giây, lấy trung bình của hai giá trị giữa, bằng 4 giây. Thiếu số liệu thì ghi chưa đo, không thay bằng 0.

## FR-19 · Kiểm tra tự động

- Chặn nộp khi thiếu lớp, kích thước không dương, tọa độ không hợp lệ, trùng mã trong cùng khung và cảm biến, hoặc cạnh làn mất đích. Hiện mã vật và chuyển thẳng đến lỗi.
- Cảnh báo với dữ liệu 10 Hz khi yaw suy ra từ quaternion thay đổi trên 5° theo cung ngắn trong cùng hệ thế giới giữa hai khung, kích thước lệch trên 10% so với trung vị track hoặc vị trí lệch dự đoán trên 1 m. Khi khoảng thời gian đổi, hiệu chỉnh và đo lại ngưỡng. Người gán sửa hoặc ghi lý do bỏ qua.
- E11 kiểm 91 track, hướng có 0 cảnh báo nhầm trên 6.379 cặp trong mẫu. Với vật đứng yên cách hai mốc 4 giây, nội suy theo thế giới lệch trung vị 2,4 cm so với 214 cm theo hệ xe. Không suy rộng sang mọi vật chuyển động.
- Chạy TC-25 với 1.000 lỗi cài sẵn mỗi loại trên bản sao và đối chứng sạch. Ghi số phát hiện đúng, bỏ sót và báo nhầm riêng theo loại. Giữ riêng tập chọn ngưỡng và tập đánh giá.
