# 18 · Quy ước lập trình và tích hợp mã

[Tất cả vai trò](../README.md) · [Thư mục này](README.md) · Triển khai VAM trên Xtreme1 v0.9.3 · Đợt 1

Mã và tài liệu nằm ở [VAM-Tool](https://github.com/Pennywise111124/VAM-Tool). Dùng `origin` cho repo này và `upstream` cho Xtreme1. Thành viên tạo nhánh việc từ `main` và mở PR vào `main`, không đẩy trực tiếp. Chỉ Lead merge. Bước kiểm tra tự động trên PR (B7 trong kế hoạch cũ) sẽ chạy tại repo chung khi được thiết lập. Tách kiểm tra tài liệu ở gốc khỏi build frontend và backend dưới `code/vam/`. Chạy kiểm tra mã và tài liệu theo [hướng dẫn](../../code/README.md). Chỉ ghi nhận build hoặc kiểm thử nghiệp vụ khi có kết quả riêng.

## Trước khi viết mã

Mỗi thay đổi có một yêu cầu, ca thử, người thực hiện và người kiểm tra chéo. Ví dụ FR-21 đi với TC-18A, TC-18B và TC-19. Thống nhất ví dụ đầu vào và kết quả trước khi chia frontend và backend. Đặt tên nhánh theo mã yêu cầu và việc, ví dụ `FR-21-K08-task-lock`. Dùng mã thành viên trong thông điệp commit theo README gốc.

## Quy ước chung

- Giữ cơ chế build của main, image-tool và pc-tool trong Xtreme1. Phân biệt trường camelCase của Xtreme1 với snake_case trong VAM ở lớp chuyển đổi. Không đổi cấu hình JSON toàn bộ Spring Boot chỉ để phù hợp một API mới. Giữ text-tool build được dù chưa thuộc phạm vi VAM.

- TypeScript khai báo kiểu cho phản hồi và sự kiện vùng vẽ. Java kiểm tra DTO ở controller và quy tắc nghiệp vụ trong use case. Python dùng cho chuyển đổi dữ liệu và kiểm thử độc lập. JSON của VAM dùng snake_case như [08 · Hợp đồng API](../02_Backend/08_API.md). Mã vật lưu chuỗi, không ép mã có số 0 đầu thành số.
- Ghi đơn vị trong tên trường khi có thể nhầm như timestamp_us, yaw_rad (góc dẫn xuất để hiển thị, hộp 3D lưu rotation theo thứ tự w, x, y, z). Chỉ đổi đơn vị ở ranh giới nhập, hiển thị, xuất. Một bảng chuyển đổi loại nhãn dùng chung.
- Khi đổi schema, thêm mẫu trước và sau, đánh phiên bản mới, kiểm tra đọc gói cũ và mô tả cách quay lại. Không đổi nghĩa một trường đã có.
- Lỗi trả mã ổn định cho phần mềm và thông báo tiếng Việt cho người dùng. Log request_id, mã việc, phiên bản, thời gian và loại lỗi. Loại bỏ token, ảnh, nhãn thật và dữ liệu cá nhân.
- Không trộn thay đổi định dạng hàng loạt với sửa logic. Đặt dữ liệu thật ngoài repo. Các đoạn mã bên thứ ba phải có nguồn và phiên bản theo [20 · Quản lý truy cập, dữ liệu và giấy phép](../08_DevOps/20_Bao_mat.md).

## Mẫu mô tả thay đổi

| Mục | Ví dụ cho FR-21 |
|---|---|
| Tình huống | Một tab gửi hai thay đổi khác nhau từ phiên bản 5, lần đầu đã lưu bản 6 |
| Thay đổi | Từ chối lần lưu có base_rev 5 với cùng khóa còn hiệu lực |
| Kiểm tra | TC-18A kiểm tra khóa, TC-18B kiểm tra phiên bản, thử gửi lại client_op và mất mạng sau khi ghi |
| Ảnh hưởng | UI hiển thị xung đột, API trả 409, nhật ký chỉ ghi một lần |
| Khôi phục | Quay về bản đã thử. Nếu cơ chế cũ ghi đè, tạm khóa đường ghi liên quan |

## Kiểm tra chéo

Người khác chạy lại ví dụ trên môi trường sạch. Kiểm tra cả nhánh thành công và thất bại, quyền đọc, quyền sửa, lịch sử, tương thích schema và liên kết tài liệu. Với thay đổi vùng vẽ, đính kèm ảnh mẫu tự tạo trước và sau. Với xử lý hình học, ghi sai số lớn nhất. Chỉ hợp nhất khi ca liên quan đạt và có người duyệt. Ghi lỗi nghiêm trọng vào bộ hồi quy.
