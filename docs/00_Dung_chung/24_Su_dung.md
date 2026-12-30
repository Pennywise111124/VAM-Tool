# 24 · Hướng dẫn sử dụng theo vai trò

[Tất cả vai trò](../README.md) · [Thư mục này](README.md) · Triển khai VAM trên Xtreme1 v0.9.3 · Đợt 3

**Luồng cần kiểm tra trên Xtreme1 đã tích hợp VAM.** Mở “My tasks” trên trang chính. Từ đó chọn nhiệm vụ để vào trình vẽ ảnh hoặc LiDAR theo phân công. Nếu máy chỉ có bản gốc, các màn hình quản lý nhiệm vụ VAM chưa xuất hiện. Có thể xem [mockup](../04_Frontend_2D/mockup/VAM_mockup.html). Tên nút và phím cần xác nhận trên bản chạy thật trước bàn giao. Chuẩn bị tài khoản được cấp và đúng mạng dự án.

## Quản lý

1. Vào Quản lý, chọn dự án thử và danh mục lớp. Thêm người gán, người duyệt 1 và người duyệt 2 khác nhau.
2. Chọn Nạp dữ liệu, chọn đoạn đã đăng ký. Đọc số khung, camera, điểm, tư thế và bản đồ. Nếu thiếu thành phần bắt buộc, ghi mã tiến trình cho người quản trị.
3. Chọn khoảng khung, tạo từng việc theo loại nhãn. Thử một việc hộp ảnh trước. Kiểm tra người nhận trong danh sách.
4. Sau nghiệm thu, chọn bản đã khóa, xuất gói VAM, nhập vào dự án thử trống và đối chiếu báo cáo. Nếu cần sửa tiếp, mở lại có lý do và giữ nguyên bản cũ.

## Người gán

Mở My tasks, ưu tiên bài bị trả. Xem đúng đoạn, khung và lớp đang chọn. Kiểm tra có quyền sửa trước khi thao tác.

| Việc | Thao tác mẫu | Tự kiểm |
|---|---|---|
| Hộp 2D | Nhấn B, kéo quanh xe, đặt mã xe-17 | Lật qua khung kế, giữ đúng mã |
| Mặt nạ | L đặt đỉnh, P tô, E tẩy | Phóng to kiểm tra nền và lỗ |
| Hộp 3D | Chọn cụm điểm, đặt hộp, chỉnh ba góc | Kiểm tra đáy và mũi xe |
| Điểm | Khoanh cụm, xoay lại, bỏ phần nền | Xem số điểm, lớp và cá thể |
| Làn | L đặt đỉnh theo chiều chạy, chọn đầu nối | Kiểm tra mũi tên và quan hệ |

Phím chính trên bản web, xem đủ bằng phím **?** trong trình vẽ:

| Việc | Ảnh 2D | Mặt nạ | LiDAR |
|---|---|---|---|
| Vẽ | B hộp, P đa giác, L đường, D điểm, E elip | P cọ, E tẩy, L đa giác, N mặt nạ mới, Shift+lăn đổi cỡ cọ | F quét cụm điểm để tạo hộp |
| Đổi khung | ← → | ← → | ← → |
| Vật qua các khung | O bị che, Shift+O ra khỏi cảnh, K mốc | | O, Shift+O, K |
| Gộp, tách, nhóm | Shift+M, Shift+S, Shift+G | Shift+M, Shift+G | Shift+M, Shift+S, Shift+G |
| Xóa, có hỏi trước | Delete | Delete, chỉ ở khung này | Delete |
| Ẩn hoặc hiện vật đang chọn | H | H | H |
| Chỉ hiện vật đang chọn, chưa chọn thì ẩn hết | Shift+H | Shift+H | Shift+H |
| Khóa hoặc mở khóa vật đang chọn | Shift+K | Shift+K | Shift+K |
| Thẻ của vật để xem và sửa tại chỗ | Chuột phải vào vật | Chuột phải vào vật | Chuột phải vào hộp, khung chiếu hoặc ảnh camera |

Khi bấm nút vẽ, chọn **Track** nếu theo dõi vật qua nhiều khung, **Shape** nếu chỉ vẽ ở một khung.

**Khi chuyển khung.** Tuần đầu, khung chưa gán để trống. Vẽ và chọn lại mã xe nếu vật còn trong ảnh. Track vẽ ở một khung luôn có mặt ở mọi khung sau đó. Sửa hộp ở khung nào thì khung đó thành mốc và phần mềm tính các khung ở giữa. Dùng Shift+O ở khung mà xe đã ra khỏi cảnh, K để bỏ mốc và cho phép tính lại. O giữ hộp khi xe bị che. Delete xóa track ở mọi khung, còn Shape chỉ có một khung. Cả hai đều hỏi trước và hoàn tác được bằng Ctrl+Z.

**Thẻ trong Results.** Mỗi vật mở và đóng chi tiết riêng bằng mũi tên. Nút trên thẻ nào thì sửa vật của thẻ đó. Ẩn vật chỉ đổi cách hiển thị, không đổi nhãn.

Cả ba trang xếp vật dưới lớp của nó, kèm số vật. Bấm tên lớp thì vật vẽ tiếp theo mang lớp đó. Khóa, mắt và thùng rác ở dòng lớp tác động lên mọi vật của lớp trong khung. Nút ba chấm cạnh Instances xóa mọi vật đang liệt kê, có hỏi trước và hoàn tác được.

**Tag của khung.** Ở trang 2D, bấm nút Tag (Shift+T) rồi chọn tên để mô tả cả khung, ví dụ thời tiết. Tag có thuộc tính riêng, nằm ở mục Frame tags phía trên danh sách vật. Quản lý thêm Tag và thuộc tính của nó trên trang Create của dự án.

**Khung có nhiều vật.** Thanh phía trên danh sách dùng để tìm theo ID, lọc theo lớp, trạng thái hoặc thuộc tính và đổi thứ tự. Khi đang lọc, cảnh cũng chỉ hiện các vật khớp, như CVAT. Vật đang chọn vẫn được giữ lại dù sau khi sửa không còn khớp. Bấm một vật trong cảnh thì danh sách tự cuộn tới thẻ của vật đó. Ba nút bên cạnh ẩn, khóa và thu gọn mọi vật đang liệt kê. Bản 3D xếp vật theo lớp nên mỗi lớp cũng có nút ẩn và khóa.

**Khóa vật.** Vật bị khóa vẫn chọn và xem được nhưng không dời, sửa, đổi lớp hay xóa được. Khóa chỉ để tránh sửa nhầm trong tab đang mở, không lưu vào nhãn và mất khi tải lại trang, giống CVAT.

Nhấn Ctrl+S, chờ báo đã lưu, xem cảnh báo rồi nộp. Nếu có lỗi bị trả, bấm từng góp ý, sửa, trả lời cách sửa và nộp lại qua vòng 1. Không tự đóng lỗi. Khi AI gợi ý, chỉ nhận phần đã kiểm tra.

## Người duyệt 1

Mở từng việc chờ duyệt. Kiểm tra thiếu vật, lớp, biên, kích thước. Chọn vị trí rồi tạo lỗi có khung và lý do cụ thể. Ví dụ “Khung 42, cạnh phải hộp xe-17 cắt vào thân xe”. Trả bài nếu cần sửa. Khi nhận lại, xác nhận từng lỗi của vòng 1. Nếu vòng 2 còn lỗi đã trả lời, chuyển sang vòng 2 để kiểm tra.

## Người duyệt 2

Đối chiếu cùng vật qua nhiều khung, vị trí giữa ảnh và điểm, hướng làn và quan hệ. Nếu mã xe thay đổi giữa hai mốc 40 và 42, tạo lỗi ở 42 và trả. Sau lần nộp lại, kiểm tra lại đoạn 40–43, đóng lỗi hoặc yêu cầu sửa tiếp. Chỉ nghiệm thu khi hết lỗi cả hai vòng.

## Khi gặp sự cố

- Chỉ xem được thì kiểm tra vai, bước và người đang giữ khóa. Không mở thêm tab để cố ghi.
- Mất mạng thì giữ tab, chờ kết nối và xác nhận đã lưu trước khi đóng. Tuần đầu chưa có cam kết khôi phục nháp sau khi đóng trình duyệt. Xung đột thì so từng thay đổi và áp lại trên bản mới.
- Khi báo lỗi, cung cấp mã việc, khung, thời điểm, thao tác cuối và thông báo. Không gửi mật khẩu hoặc ảnh thật ra ngoài phạm vi được phép.
