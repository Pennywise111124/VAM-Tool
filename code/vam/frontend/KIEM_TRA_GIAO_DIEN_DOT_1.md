# VAM · Giao diện đợt 1

Kiểm tra trên vamdev, Chrome headless, tài khoản thử thuộc dự án #25. Không thay đổi backend, cấu trúc dữ liệu hay thư viện. Xem thêm [hướng dẫn sử dụng](main/public/huong-dan.html).

## Phạm vi và lý do

| Ưu tiên | Quyết định | Lý do |
|---|---|---|
| Chặn thao tác | Nhận Ctrl+S và Ctrl+Z tại lớp vẽ mặt nạ. Dùng lịch sử điểm ảnh của mặt nạ. | Lệnh hoàn tác hộp không phục hồi được nét cọ. Phím lưu im lặng khiến người gán tưởng công việc đã được ghi. |
| Chặn thao tác | Đặt con trỏ từ phần đệm của ô mật khẩu, giữ nút hiện mật khẩu. | Trước đây người dùng phải bấm vào dải nhập hẹp. |
| Chặn thao tác | Tách danh sách việc cá nhân và dự án quản lý. Tải hết theo con trỏ trước khi đếm. | Truy vấn dành cho người được giao việc không trả danh sách của quản lý. Không gọi chi tiết từng hàng. |
| Chặn thao tác | Chọn vật theo khung ở trang duyệt, hiển thị đầy đủ mã nhãn. | Mã vật và mã nhãn khác nhau. Người duyệt không cần chép thủ công. |
| Thường xuyên | Trang chủ ưu tiên việc bị trả. Trang Việc của tôi tra cứu cả lịch sử. Hộp đã nghiệm thu chỉ có Xem. | Người gán tìm việc tiếp theo nhanh mà vẫn tra cứu được bài cũ. |
| Thường xuyên | Vẽ hộp bằng kéo, đặt trước lớp, bảng bên phải và thanh khung thực. | Tránh bảng chọn che vùng vẽ. Khi chưa có lớp, giữ bước hỏi lớp. |
| Thường xuyên | Lưu rồi nộp trong trình vẽ ảnh bằng khóa hiện có, cảnh báo khung trống, hỏi xác nhận. | Nộp nhầm bản cũ rủi ro hơn một bước xác nhận. Nộp ở trang chi tiết vẫn cần đóng tab vẽ. |
| Thường xuyên | Chặn duyệt khi còn góp ý theo vòng, hiển thị lý do, gộp lịch sử lưu liền nhau của cùng người. | Vòng 1 có thể chuyển tiếp góp ý vòng 2 đã trả lời. Vòng 2 cần đóng tất cả. Máy chủ vẫn quyết định quyền. |

## Phần chưa làm

- **Đợt 2.** Chưa thiết kế lại vùng nhìn 3D, thay đổi thao tác khít hộp hoặc đưa nút nộp vào 3D. Thay ngưỡng kích thước có thể loại nhầm vật thật. Giữ phím góc nhìn và tịnh tiến gốc. Đã bổ sung giờ lưu. Mặt nạ có phím cơ bản và ảnh vừa khung, chưa làm kéo bằng Space và phóng theo con trỏ. Space vốn kết thúc hình trong công cụ ảnh.
- **Đợt 3.** Chưa gửi góp ý hay duyệt trực tiếp trên canvas. Chọn mã tại trang duyệt trước để giảm lỗi mà không gán nhầm tọa độ màn hình cho ảnh gốc hoặc điểm 3D.
- **Đợt 4.** Chưa làm quy trình gắn dữ liệu, chia và giao nhiều việc, tiến độ tác vụ nền, xuất gói. Đợt này chỉ cần quản lý nhìn thấy đúng công việc. Đề nghị bổ sung GET /projects/{p}/sequences có phân trang để tiếp tục từ đoạn đã đăng ký sau khi đóng trình duyệt. Chưa cần API thống kê cho dữ liệu thử hiện tại.
- **Tùy chọn.** Chưa tự lưu hoặc tự hợp nhất xung đột. Cần thử riêng thao tác xóa cần xác nhận, mất khóa và mất phản hồi để tránh ghi đè dữ liệu. Chưa dịch toàn bộ công cụ gốc, đặc biệt phần 3D và các hộp thoại dùng chung.
- **Phím.** B và 1–9 chỉ đổi chức năng trong nhiệm vụ hộp ảnh. Phím số không thay thế điều khiển góc nhìn 3D. Chưa bật Alt+mũi tên vì cấu hình nghiệp vụ ảnh tắt sao chép, cần thử trùng track và khung đã xóa trước khi bật.

## Kiểm tra thực tế

| Kiểm tra | Kết quả |
|---|---|
| Đăng nhập | Cả bốn vị trí bấm thử ở ô mật khẩu đều đặt được con trỏ, kể cả phần đệm. |
| Người gán, quản lý | Tài khoản người gán thấy 12 việc. Quản lý thấy 13 hàng, gồm một việc chưa giao do danh sách máy chủ trả về. Không mở hay sửa việc ngoài phạm vi. |
| Màn hình | Kiểm tra trình vẽ ảnh ở 1366 × 768 và 1920 × 1080. Tại 390 × 844, trang chủ, danh sách và chi tiết đều có chiều rộng tài liệu 390 px, thanh menu ẩn và mở lại được. |
| Hộp 2D | #349 và #352 có đúng 10 hộp với cùng khung, x, y, rộng, cao. Các khung 40–43 lần lượt có 3, 3, 2, 2 hộp. #355 thử hoàn tác và làm lại, số vật từ 2 lên 3, về 2 rồi lên 3. Đã bỏ riêng hộp thử thêm vào #355 và đối chiếu nhãn ban đầu còn nguyên. |
| Mặt nạ #356 | Tô, tẩy lỗ, Ctrl+Z phục hồi tâm, Ctrl+Shift+Z tạo lại lỗ, Ctrl+S lưu. Sau tải lại có cùng 2.216 điểm ảnh đã tô, cùng giá trị băm theo vị trí và tâm lỗ vẫn trống. |
| Hộp 3D #357 | Dịch hộp sẵn có, Ctrl+Z đưa X từ 12,09 về 12,00. Làm lại và Ctrl+S, dữ liệu lưu X = 12,088, sau tải lại hiển thị 12,09. Chưa đo tạo hộp mới. |
| Khóa sửa và mất phản hồi #358 | Tab sau chỉ xem, hiện người giữ khóa. Chủ động chặn phản hồi PATCH đầu sau khi máy chủ xử lý. Lần hai gửi cùng nội dung, kết quả đúng một nhãn. |
| Nộp và duyệt #358 | Ctrl+Enter cảnh báo 41, 42, 43 trống và hỏi xác nhận. Sau nộp đã điều hướng tới #349. Chặn tải tab đích trong bài thử để tránh chiếm khóa. Góp ý theo vật, kiểm tra nút duyệt bị khóa, trả bài, bổ sung hộp, trả lời, nộp lại, đóng góp ý, chuyển vòng 2 và nghiệm thu. Sau tải lại có bản 12. |
| Chưa xác minh | Chưa ghi vào bộ dữ liệu gốc ngoài VAM vì chỉ được phép thử dự án #25. Chưa thử đa camera, tải nhiều trang thực tế, ngắt mạng kéo dài, toàn bộ phím trên macOS, nhập liệu IME và hai người thật cùng thao tác. |

Bản cuối build thành công, cổng 8190 phản hồi HTTP 200. Sau sửa làm tròn, đã mô phỏng phản hồi lưu 10 hộp để tránh ghi trùng trong #352. Hai lần nhấn lưu liên tiếp chỉ gửi một PATCH và không còn báo chưa lưu. Đã mở lại #356 với đúng 2.216 điểm ảnh, nhấn lưu khi không đổi không gửi PATCH.

### Đo thao tác 10 hộp

Chrome ở 1366 × 768. Bắt đầu khi ảnh đã tải, kết thúc khi vẽ xong hộp cuối, gồm chuyển khung và chọn công cụ, không tính thời gian lưu. Dùng cùng tọa độ trên bốn khung. Khung 43 không hiện hai xe nên dùng hai vị trí tiếp nối quỹ đạo. Hai hộp phụ ở khung 40 và 41. Mỗi lần bấm giữ 65 ms. Có khoảng nghỉ 45 ms sau chọn lớp hoặc thả chuột và 630 ms khi chuyển khung.

| Chỉ số | Bản cũ #349 | Đợt 1 #352 |
|---|---:|---:|
| Thao tác tạo 10 hộp | 30 lần bấm | 10 lần kéo |
| Thời gian vẽ riêng | 3,733 s | 1,831 s |
| Tổng kịch bản | 6,128 s | 4,191 s |

Giảm 31,6% trong **một lượt tự động hợp lệ mỗi bản**. Thời gian chờ mô phỏng có ảnh hưởng tới kết quả. Cần đo nhiều người và nhiều lần trước khi kết luận về năng suất.

Lượt đầu của bản cũ bị bảng lớp che, chỉ lưu 8 hộp. Lượt đo đủ 10 hộp dùng dữ liệu hiển thị trống trong trình duyệt và chặn ghi trùng. Hai hộp phụ được lưu riêng để đối chiếu. Lượt đầu của bản mới không chuyển được khung khi còn bật công cụ hộp. Đã sửa và thay riêng 10 hộp thử bị đặt sai trong #352 qua giao diện. Sau khi đo lại, đối chiếu hai bộ dữ liệu đã lưu bằng API.

### Tệp thay đổi so với bản sao trước đợt 1

Các đường dẫn dưới đây tương đối với thư mục frontend.

- `KIEM_TRA_GIAO_DIEN_DOT_1.md`
- `image-tool/src/businessNew/Editor.vue`
- `image-tool/src/businessNew/components/Header/index.vue`
- `image-tool/src/businessNew/hook/useFlow.ts`
- `image-tool/src/businessNew/pages/vam.ts`
- `image-tool/src/businessNew/vam/VamFrames.vue`
- `image-tool/src/businessNew/vam/VamMask.vue`
- `image-tool/src/businessNew/vam/VamPanel.vue`
- `image-tool/src/businessNew/vam/VamSession.ts`
- `image-tool/src/businessNew/vam/VamStatus.vue`
- `image-tool/src/package/image-editor/ImageView/shapeTool/RectTool.ts`
- `image-tool/src/package/image-editor/ImageView/utils/handleDrawCmd.ts`
- `main/public/huong-dan.html`
- `main/src/components/Application/src/AppProvider.vue`
- `main/src/hooks/web/useAppInject.ts`
- `main/src/layouts/default/header/index.vue`
- `main/src/locales/lang/en/routes/datasets.ts`
- `main/src/locales/lang/en/routes/models.ts`
- `main/src/locales/lang/en/routes/ontology.ts`
- `main/src/locales/lang/en/routes/profile.ts`
- `main/src/locales/lang/en/routes/recents.ts`
- `main/src/router/routes/modules/recents.ts`
- `main/src/settings/projectSetting.ts`
- `main/src/views/recents/recents/index.vue`
- `main/src/views/sys/login/Login.vue`
- `main/src/views/sys/login/SignIn.vue`
- `main/src/views/vam/LeadPanel.vue`
- `main/src/views/vam/MyTasks.vue`
- `main/src/views/vam/TaskReview.vue`
- `main/src/views/vam/workspace.less`
- `pc-tool/src/components/Header/index.vue`
- `pc-tool/src/vam/VamSession.ts`
- `shared/vam.ts`
- `shared/work.ts`
