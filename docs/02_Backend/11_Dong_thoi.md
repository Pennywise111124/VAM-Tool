# 11 · Truy cập đồng thời và toàn vẹn dữ liệu

[Mục lục](../README.md)

## Hai cơ chế khác nhau

Khóa cho biết ai đang được sửa. Phiên bản phát hiện hai yêu cầu sửa dựa trên cùng dữ liệu cũ ngay trong một tab. Giữ khóa 90 giây và gia hạn mỗi 30 giây theo đồng hồ máy chủ. Mỗi nhiệm vụ chỉ có một khóa sửa hợp lệ tại một thời điểm. Mỗi lần cấp khóa gắn với nhiệm vụ, tài khoản, phiên đăng nhập và tab. Máy chủ kiểm tra mã đã cấp cùng phiên, không dùng riêng tab_id do trình duyệt gửi làm căn cứ cấp quyền. Tab khác phải đợi khóa được nhả hoặc hết hạn rồi xin mã mới. Khi mất kết nối, hiện thời điểm lưu cuối. Hiện thay đổi chỉ được giữ trong tab đang mở. Chữ góp ý chưa gửi cũng chỉ giữ trong tab, riêng cho từng tài khoản. FR-22 sẽ bổ sung nháp nhãn khôi phục được sau khi đóng tab. Luôn xác minh lại khóa trước khi gửi thay đổi mới.

## Thứ tự ghi một gói

1. Xác minh phiên và quyền theo dự án. Trong giao dịch, khóa dòng nhiệm vụ, đọc lại người được giao và lịch sử quyền.
2. Tìm kết quả theo task, người và client_op. Nếu trùng nội dung của lần đã thành công thì trả lại kết quả cũ cho người còn quyền đọc. Trùng mã khác nội dung trả 409.
3. Kiểm tra trạng thái đang gán hoặc cần sửa, mã khóa chưa hết hạn và phiên bản task. Với yêu cầu ghi mới, sai quyền trả 403 trước khi xét khóa. Khóa sai hoặc hết hạn trả 423 LEASE_INVALID ngay cả khi phiên bản cũng đã cũ. Khi khóa hợp lệ, task_rev hoặc base_rev cũ trả 409 STALE_REV. Không cho phép sửa bản đã nghiệm thu.
4. Kiểm tra base_rev của từng đối tượng thao tác trực tiếp. Với bản đồ, tính thêm các thay đổi quan hệ gián tiếp trong cùng giao dịch theo mục 15. Kiểm tra tệp, dữ liệu và tham chiếu. Tệp lớn được ghi trước thành đối tượng bất biến. Chỉ đổi con trỏ khi kiểm tra đủ byte và băm thành công.
5. Ghi cả gói, bao gồm dấu xóa và các mốc giữ hình nếu có. Tăng phiên bản tương ứng, ghi event và kết quả thao tác trong cùng giao dịch. Xin, gia hạn và nhả khóa chỉ cập nhật thông tin khóa, không tăng task_rev hay rev của nhãn (điều kiện thử TC-18A). Trả xác nhận sau khi hoàn tất. Thu gom tệp tạm không được tham chiếu sau thời gian lưu quy định.

## Khi mất phản hồi hoặc mất mạng

- **Hiện tại.** Phần mềm tự lưu khi chuyển khung và theo thời gian, mặc định 1 phút. Hàm dùng chung là `startAutosave` trong `frontend/shared/autosave.ts`, mỗi trang vẫn lưu bằng đường có sẵn nên khóa và phiên bản được kiểm tra như khi bấm Save. Lần lưu chưa được xác nhận hoặc cần hỏi lại thì chờ người dùng bấm Save. Nếu phản hồi bị mất, giữ thay đổi trong tab, báo chưa xác nhận và gửi lại cùng client_op khi còn quyền. Đọc lại nhãn thành công mới coi là xong lần lưu. Nếu có người lưu xen, trang chuyển sang chỉ xem và nói lý do, chưa có màn hình so hai bản. Nếu tab đóng trước khi máy chủ nhận dữ liệu, bản nháp có thể mất.
- **Cần làm, FR-22.** Lưu nháp theo tài khoản, dự án, nhiệm vụ và phiên bản. Khi mở lại phải xác thực đúng người. Gửi từng gói theo thứ tự. Sau khi nhận bản 9, cập nhật gói tiếp theo từ bản 9 và các rev nhãn trả về. Không gắn số phiên bản mới vào nháp cũ khi phát hiện xung đột.
- **Khi hết khóa.** Đọc lại nhiệm vụ sau khi có khóa mới. Nếu thay đổi đã được máy chủ ghi, dùng kết quả cũ để xác nhận. Nếu chưa ghi, cho người dùng so sánh rồi phát lệnh mới có mã mới. Chỉ xóa nháp sau khi xác nhận hoặc khi chính người dùng bỏ thay đổi.
- **Hai yêu cầu trùng đến cùng lúc.** Tra cứu client_op trong lúc giữ khóa dòng nhiệm vụ. Ràng buộc duy nhất trong bảng operation bảo đảm chỉ một giao dịch ghi. Cùng mã đã thành công trả lại kết quả cũ. Lượt từ chối không tạo sự kiện thay đổi nhãn.

## Kịch bản phục hồi

| Tình huống | Người dùng thấy | Cách kiểm tra |
|---|---|---|
| Hai máy mở một việc | Máy B chỉ xem, thấy ai giữ khóa | B không thể sửa kể cả gọi API trực tiếp |
| Khóa cũ L1 sau khi tab khác đã nhận L2 | 423, xin lại quyền sửa | [TC-18A](../09_QA/22_Test_cases.md#tc-18a) thử 20 lượt với phiên bản còn đúng |
| [TC-18B](../09_QA/22_Test_cases.md#tc-18b) · Hai yêu cầu khác nhau từ cùng tab, cùng phiên bản và khóa hợp lệ | Một bản thành công, một bản xung đột | Thử 20 lần, kiểm tra nội dung bản thắng và chỉ một lần tăng rev |
| Mạng đứt sau khi server đã lưu | Chờ xác nhận | Gửi lại cùng client_op, đúng một event |
| Cần làm · Mất mạng 60 giây khi đang vẽ | Có nháp chưa đồng bộ | Sau kết nối kiểm tra quyền, khóa, rev rồi mới gửi. Nếu khác hiển thị so sánh, chọn áp lại từng thay đổi |
| Cần làm · Trình duyệt đóng | Khôi phục nháp đúng người, dự án, task và phiên bản | Lưu nháp khi thao tác, gửi sau 2 giây dừng. Không cho tài khoản sau đọc nháp cũ |
| Quản lý mở lại | Hiện lý do, bản làm việc mới | Băm bản nghiệm thu cũ không đổi kể cả sau lần nghiệm thu tiếp |

Trong Spring Boot, khóa dòng `vam_task` trong giao dịch MySQL trước khi kiểm tra phiên bản. Không giữ giao dịch mở suốt 90 giây. Khóa sửa có thời hạn được lưu trên nhiệm vụ và gia hạn độc lập. Kiểm tra cả đường ghi gốc đã nêu tại [mục 06](06_Tich_hop_Xtreme1.md), nhãn điểm, bản đồ, tệp nhập và tác vụ nền.
