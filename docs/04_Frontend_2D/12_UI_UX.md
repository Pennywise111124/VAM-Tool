# 12 · Thiết kế màn hình và tương tác

[Tất cả vai trò](../README.md) · [Thư mục này](README.md) · Triển khai VAM trên Xtreme1 v0.9.3 · Đợt 1

[Mockup sáu màn hình](mockup/VAM_mockup.html) dùng để đối chiếu bố cục. Trong Xtreme1, mở danh sách và trang quản lý từ main, ảnh từ image-tool, hộp 3D, điểm và bản đồ từ pc-tool. Giữ thanh trạng thái quyền, task, khung, phiên bản và lưu nhất quán giữa các trang. Không mang token vào URL khi điều hướng.

## Từ đăng nhập tới hoàn thành

| Màn hình | Thao tác chính | Trạng thái phụ cần thiết |
|---|---|---|
| Đăng nhập và chọn dự án | Xác nhận tài khoản, chọn dự án có quyền | Phiên hết hạn quay lại đăng nhập, khôi phục đúng trang nếu còn quyền |
| Việc của tôi | Lọc theo vai, bước, mã đoạn. Đưa bài bị trả lên đầu | Chưa có việc hiển thị người liên hệ. Mở bài lỗi tới đúng vật trong tối đa hai lần bấm |
| Ảnh 2D | Chọn camera, hộp, vùng, cọ, tẩy. Đổi lớp và track ở bên phải | Không có ảnh thì báo khung và cảm biến. Vẫn xem được phần dữ liệu khác |
| Không gian 3D | Góc nhìn chính cùng mặt trên, bên và trước. Chọn điểm hoặc hộp | Hiện số điểm được chọn trên tổng số. Báo rõ khi hiển thị bản giảm điểm |
| Bản đồ | Đổi góc nhìn từ trên, chọn tim làn, chỉnh đỉnh, nối làn | Trước xóa hiển thị số liên kết bị ảnh hưởng. Cảnh báo thiếu biên |
| Duyệt | Chọn lỗi, nhảy đến vật, so bản sửa, phản hồi hoặc trả bài | Nút bị khóa giải thích lỗi và vòng cần xử lý theo [02 · Quy tắc nghiệp vụ và phân quyền](../01_PM_BA/02_Nghiep_vu.md) |
| Quản lý | Nạp dữ liệu, chia việc, giao người, theo dõi, xuất | Hiển thị tiến độ và báo cáo thiếu. Không hiện thành công chỉ vì đã vào hàng đợi |

## Thanh thời gian của hộp 2D và 3D

Hiển thị bằng chữ và ký hiệu riêng cho khung đã gán, hộp nội suy, khung chưa gán, khung bị xóa và vật ra khỏi cảnh. Khung chưa gán không được tính là người dùng đã xác nhận không có vật. Tuần đầu, khi chuyển từ 40 sang 41 chưa gán, ẩn ngay hình ở 40. Nếu cần kiểm tra, cho nhảy tới mốc trước hoặc sau. Tuần sau khi bật nội suy, hộp nháp có nét đứt và nhãn nguồn.

Trước khi xác nhận Delete, hiện mã vật, camera nếu có, số khung và các mốc lân cận cần chốt. Sau khi xóa, cho phép hoàn tác. K chỉ thay đổi mốc, X đánh dấu ra khỏi cảnh. Tắt thao tác không phù hợp với trạng thái. Xem [quy tắc dữ liệu](../03_Data/09_Du_lieu.md).

## Hành vi chung của ba vùng vẽ

Thanh trên giữ tên việc, vai, trạng thái khóa và lưu. Thanh trái là công cụ theo loại. Trung tâm là vùng vẽ, bên phải là lớp, vật và lỗi. Thanh thời gian ở dưới đánh dấu khung chính, thay đổi và lỗi. Đổi khung giữ mã vật đang theo dõi nhưng bỏ chọn hình cũ nếu vật vắng mặt. Bản đồ dùng cùng bối cảnh thời gian để xem xe, hình học làn giữ trong hệ thế giới.

| Trạng thái | Thông báo gợi ý | Hành động |
|---|---|---|
| Đang gửi | Đang lưu 2 thay đổi | Cho tiếp tục vẽ, chờ xác nhận trước nộp |
| Đã lưu | Đã lưu bản 9 | Có thể nộp nếu hết lỗi chặn |
| Mất mạng | Tuần 1 báo chưa xác nhận, giữ tab mở. Tuần 2 báo số thay đổi còn trong nháp cục bộ | Kết nối lại, xác minh đúng phiên bản rồi đồng bộ |
| Xung đột | Dữ liệu trên máy chủ đã đổi | Xem hai bản, giữ nháp trước khi chọn |
| Chỉ xem | Người khác đang sửa hoặc bài đã khóa | Xem lịch sử, ẩn thao tác thay đổi |

Phím tắt chỉ hoạt động khi vùng vẽ có tiêu điểm. Cho sửa, báo trùng và khôi phục mặc định. Luôn có nút tương đương. Dùng chữ hoặc biểu tượng kèm màu. Thử chuyển theo thứ tự bằng Tab, gõ lý do mà không kích hoạt công cụ, đổi kích thước cửa sổ rồi kiểm tra vị trí hộp với TC-13.
