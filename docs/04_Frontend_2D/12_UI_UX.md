# 12 · Thiết kế màn hình và tương tác

[Mục lục](../README.md)

Bản web đã có các trang đăng nhập, dự án, việc của tôi, duyệt và trình vẽ ảnh, mặt nạ, hộp 3D. Chỗ nào trang này khác bản đang chạy thì báo Lead. Vùng vẽ điểm và bản đồ chưa có.

Mở danh sách và trang quản lý từ main, ảnh từ image-tool, hộp 3D, điểm và bản đồ từ pc-tool. Giữ thanh trạng thái quyền, task, khung, phiên bản và lưu nhất quán giữa các trang. Không mang token vào URL khi điều hướng.

## Từ đăng nhập tới hoàn thành

| Màn hình | Thao tác chính | Trạng thái phụ cần thiết |
|---|---|---|
| Đăng nhập và chọn dự án | Xác nhận tài khoản, chọn dự án có quyền | Phiên hết hạn quay lại đăng nhập, khôi phục đúng trang nếu còn quyền |
| Việc của tôi (My tasks) | Lọc theo nhóm việc, loại, trạng thái, vòng chờ duyệt. Tìm theo mã việc, dự án, đoạn. Đưa bài bị trả lên đầu | Chưa có việc thì báo chờ quản lý giao. Mở bài lỗi tới đúng vật trong tối đa hai lần bấm |
| Ảnh 2D | Chọn camera, hộp, vùng, cọ, tẩy. Đổi lớp và track ở bên phải | Không có ảnh thì báo khung và cảm biến. Vẫn xem được phần dữ liệu khác |
| Không gian 3D | Góc nhìn chính cùng mặt trên, bên và trước. Chọn điểm hoặc hộp | Hiện số điểm được chọn trên tổng số. Báo rõ khi hiển thị bản giảm điểm |
| Bản đồ | Đổi góc nhìn từ trên, chọn tim làn, chỉnh đỉnh, nối làn | Trước xóa hiển thị số liên kết bị ảnh hưởng. Cảnh báo thiếu biên |
| Duyệt | Chọn lỗi, nhảy đến vật, so bản sửa, phản hồi hoặc trả bài | Nút bị khóa giải thích lỗi và vòng cần xử lý theo [02 · Quy tắc nghiệp vụ và phân quyền](../01_PM_BA/02_Nghiep_vu.md) |
| Quản lý | Nạp dữ liệu, chia việc, giao người, theo dõi, xuất | Hiển thị tiến độ và báo cáo thiếu. Không hiện thành công chỉ vì đã vào hàng đợi |

## Thanh thời gian của hộp 2D và 3D

Hiển thị bằng chữ và ký hiệu riêng cho khung đã gán, hộp nội suy, khung chưa gán, khung bị xóa và vật ra khỏi cảnh. Khung chưa gán không được tính là người dùng đã xác nhận không có vật. Việc hộp mới dùng nội suy: track có mặt ở mọi khung từ mốc đầu tới khi ra khỏi cảnh, khung giữa hai mốc được tính. Có nút nhảy tới mốc trước, mốc sau và tới khung trống kế tiếp. Ô số khung để trống thì giữ khung đang mở.

Trước khi xác nhận Delete, hiện mã vật, camera nếu có, số khung và các mốc lân cận cần chốt. Sau khi xóa, cho phép hoàn tác. K chỉ thay đổi mốc, Shift+O đánh dấu ra khỏi cảnh. Tắt thao tác không phù hợp với trạng thái. Xem [quy tắc dữ liệu](../03_Data/09_Du_lieu.md).

## Hành vi chung của ba vùng vẽ

Thanh trên giữ tên việc, vai, trạng thái khóa và lưu. Thanh trái là công cụ theo loại. Trung tâm là vùng vẽ, bên phải là lớp, vật và lỗi. Thanh thời gian ở dưới đánh dấu khung chính, thay đổi và lỗi. Đổi khung giữ mã vật đang theo dõi nhưng bỏ chọn hình cũ nếu vật vắng mặt. Bản đồ dùng cùng bối cảnh thời gian để xem xe, hình học làn giữ trong hệ thế giới.

Chữ trên giao diện viết bằng tiếng Anh. Cột giữa ghi ý của thông báo, không phải nguyên văn.

| Trạng thái | Ý của thông báo | Hành động |
|---|---|---|
| Đang gửi | Đang lưu 2 thay đổi | Cho tiếp tục vẽ, chờ xác nhận trước nộp |
| Đã lưu | Đã lưu bản 9 | Có thể nộp nếu hết lỗi chặn |
| Mất mạng | Lần lưu chưa được xác nhận, thay đổi còn giữ trong tab. FR-22 sẽ báo thêm số thay đổi trong nháp | Kết nối lại, xác minh đúng phiên bản rồi đồng bộ |
| Xung đột | Dữ liệu trên máy chủ đã đổi | Hiện chuyển sang chỉ xem và báo tải lại. FR-22 sẽ cho xem hai bản, giữ nháp trước khi chọn |
| Chỉ xem | Người khác đang sửa hoặc bài đã khóa | Xem lịch sử, ẩn thao tác thay đổi |

## Màu, chữ và bàn phím

Quy ước chung cho trang quản lý và hai trình vẽ. Sửa giao diện thì giữ theo bảng này.

| Mục | Quy ước |
|---|---|
| Màu chính trên nền sáng | `#087568`, chữ trắng trên màu này đạt 5,59:1. Khai báo ở `main/build/config/themeConfig.ts` và `main/src/design/color.less`, hai chỗ phải giống nhau |
| Màu nhấn trên nền tối | `#57ccef` cho công cụ đang chọn và nút chính. Không dùng làm chữ trên nền trắng |
| Màu lỗi trên nền sáng | `#aa3b2e` |
| Tương phản | Chữ và chữ gợi ý trong ô nhập từ 4,5:1. Viền ô nhập từ 3:1 |
| Trạng thái khung | Đã gán là màu đặc, chưa lưu có sọc chéo, đang tải có vạch dọc. Trình đọc màn hình nhận số khung và trạng thái bằng chữ |
| Nút biểu tượng | Dùng thẻ `button`, có `aria-label` nói rõ hành động và vật |
| Thao tác hiện khi rê chuột | Phải hiện cả khi dùng Tab tới và trên màn hình cảm ứng |
| Vòng focus | Chỉ hiện khi dùng bàn phím. Không đặt `outline: none` cho cả trang |
| Chuyển động | Tắt khi hệ điều hành đặt giảm chuyển động |

Trong trình vẽ, nút được chọn bằng Tab nhận Enter và Space. Nút vừa bấm bằng chuột thì không, hai phím đó thuộc về vùng vẽ: Space kéo ảnh, Enter đóng vùng đang vẽ. Mép khung camera và khung góc nhìn phụ ở bản 3D đổi kích thước bằng phím mũi tên, Enter trả về cỡ thường. Cửa sổ nhỏ thì các khung phụ tự thu lại để chừa chỗ cho vùng 3D.

**Còn thiếu.** Nút ba chấm trên cột công cụ cao 18 px, chuột phải vào công cụ cũng mở được bảng này. Nút nhích hộp ở ba góc nhìn phụ của trang 3D và nút Back ở trang chi tiết model chưa bấm được bằng phím. Mới thử trên trình duyệt nhân Chromium, chưa thử Firefox, Safari và trình đọc màn hình.

Phím tắt không chạy khi đang gõ chữ. Hiện phím cố định, xem bằng phím **?**. FR-33 sẽ cho sửa, báo trùng và khôi phục mặc định. Luôn có nút tương đương. Dùng chữ hoặc biểu tượng kèm màu. Thử chuyển theo thứ tự bằng Tab, gõ lý do mà không kích hoạt công cụ, đổi kích thước cửa sổ rồi kiểm tra vị trí hộp với TC-13.
