# 23 · Đo hiệu năng, năng suất và chất lượng

[Tất cả vai trò](../README.md) · [Thư mục này](README.md) · Triển khai VAM trên Xtreme1 v0.9.3 · Đợt 3

## Thiết kế phép đo

Mục tiêu là biết một người hoàn thành được bao nhiêu nhãn đạt chất lượng trong một giờ. So từng loại riêng, tránh lấy tốc độ vẽ hộp làm đại diện cho bản đồ.

1. Chọn bộ cảnh được phép sử dụng, tách phần chỉnh thuật toán khỏi phần đánh giá. Khóa phiên bản đáp án, danh sách vật, tiêu chí loại mẫu và cấu hình trước thử. Thiếu nhãn chuẩn thì dùng hai người kiểm độc lập, giải quyết bất đồng và ghi nguồn.
2. Bắt đầu với ít nhất 3 người, tập 15 phút. Mẫu hộp 3D có 20 xe trong 10 giây. Đây là phép thử nhỏ. Với mỗi loại còn lại, chọn các đoạn tương đương về số vật, che khuất và độ phức tạp, ghi số lượng thực tế.
3. A là gán tay. B dùng hỗ trợ phù hợp loại nhãn. C dùng gợi ý AI nếu có. Luân phiên thứ tự ABC, BCA, CAB giữa người thử. Đổi bộ cảnh tương đương để hạn chế nhớ đáp án. Nếu một cách không có cho loại đó, ghi không áp dụng và so hai cách còn lại.
4. Bắt đầu khi nhận việc, kết thúc khi nghiệm thu. Tách thời gian thao tác, chờ máy, sửa, duyệt và chờ người khác. Báo cả tổng công lao động và thời gian lịch. Không bỏ lượt thất bại. Người chấm dùng cùng quy tắc và nếu có thể không biết cách tạo.

## Đơn vị năng suất và chất lượng

| Loại | Đầu ra tính trong một giờ công | Chất lượng và lỗi cần đếm |
|---|---|---|
| Hộp 2D | Hộp được duyệt trên một ảnh | IoU hình chữ nhật, sai lớp, thiếu và thừa vật |
| Vùng 2D | Mặt nạ cá thể được duyệt | IoU pixel theo lớp, lỗi biên và lỗ |
| Hộp 3D | Hộp theo khung, báo thêm track hoàn chỉnh | IoU khối 3D, lệch tâm mét, góc và số lần đổi ID. Tách IoU nhìn từ trên |
| Nhãn điểm | Nghìn điểm đã duyệt và số cụm vật | IoU theo lớp trên chỉ số gốc, trung bình các lớp có mẫu, lỗi ghép cá thể |
| HDMap | Mét tim làn và số làn đã duyệt | Khoảng cách hai chiều khi lấy mẫu cùng bước, cạnh nối đúng, thiếu và thừa |

Tách kết quả theo chế độ gán tay và nội suy. Không đưa khung chưa gán ra làm đáp án âm. Trong vùng đã có nhãn chuẩn, một hộp bị xóa nhầm vẫn tính là bỏ sót. Báo lỗi yaw theo cung ngắn riêng với sai lệch hướng 3D toàn phần theo quaternion.

Ghép một vật dự đoán với tối đa một vật chuẩn cùng lớp, cùng khung và cảm biến. Chốt ngưỡng ghép trước khi chấm, báo riêng trường hợp không ghép. IoU là phần giao chia phần hợp. Với nhãn điểm, IoU lớp bằng số điểm đúng chia tổng điểm thuộc lớp ở một trong hai bản. Với quan hệ làn, độ chính xác bằng số cạnh đúng trên số cạnh dự đoán, độ bao phủ bằng số cạnh đúng trên số cạnh chuẩn. Mẫu số bằng 0 thì ghi không áp dụng.

## Tính và diễn giải

Năng suất = số đơn vị đạt × 3.600 / tổng giây công. Hệ số tăng = năng suất có hỗ trợ / năng suất thủ công. Ví dụ giả định 60 hộp trong 30 phút đạt 120 hộp/giờ, trong 15 phút đạt 240 hộp/giờ. Tăng 2 lần, giảm 50% thời gian. Mốc thử 3D của nhóm còn yêu cầu độ khớp giảm không quá 0,02. Các loại khác phải chốt ngưỡng riêng. Báo từng người, trung vị và khoảng biến thiên.

## Tải và tính nhất quán

Theo [19 · Triển khai và vận hành](../08_DevOps/19_Van_hanh.md), thử lần lượt 5 người thật, 10, 50 và 100 phiên giả lập. Mỗi phiên có việc riêng, chạy thêm tình huống tranh chấp có chủ đích tách khỏi luồng thường. Ghi thời gian làm nóng, thời lượng, số yêu cầu, độ trễ và byte truyền. Chạy ba lượt mỗi mức giả lập với cùng cấu hình. Mỗi phiên lưu 10 giây/lần và chuyển khung 5 giây/lần. Đo thêm mức đỉnh chuyển mỗi giây, ghi riêng. Mỗi lượt 10 phút sau làm nóng. Xếp n thời gian tăng dần, lấy vị trí làm tròn lên của 0,95 × n, đếm từ 1. Với 100 mẫu lấy mẫu thứ 95. Không lấy trung bình các p95 để kết luận.

TC-20 đo khả năng làm việc cùng lúc của 5 người trong 30 phút ở tuần đầu. TC-45 đo riêng 5 người thật trong 10 phút và tải giả lập với tài khoản độc lập. TC-45 yêu cầu p95 lưu dưới 500 ms và 0 lỗi ở luồng thường. Đếm riêng yêu cầu xung đột phải bị chặn. Đọc lại nhãn, so mã nhiệm vụ, số event và phiên bản để phát hiện ghi sai dù phản hồi thành công. Tách độ trễ API khỏi thời gian giao diện hiển thị.

**Ví dụ kiểm tra cách tính.** Trong 100 lần lưu giả định, 95 lần mất 420 ms và 5 lần mất 800 ms. p95 là 420 ms. Nếu một lần ghi sai nhãn thì lượt này vẫn trượt. Với TC-33, chỉ cần một trong 50 lần bấm mất đúng 1.000 ms thì trượt dù p95 dưới ngưỡng.

| Mã lượt | Người hoặc phiên | Loại, chế độ | Mẫu, phiên bản | Giây công | Đạt, lỗi | Chất lượng | Số đo hệ thống | Minh chứng |
|---|---|---|---|---|---|---|---|---|
| — | — | — | — | — | Chưa đo | — | — | — |
