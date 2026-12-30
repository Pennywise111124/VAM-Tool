# Kiểm tra giao diện VAM · A và đợt 2–4

Thử bằng Chrome tự động trên vamdev tại `127.0.0.1:8190`. Dùng tài khoản thử do nhóm cấp. Hình ảnh và điểm là dữ liệu giả lập. Kết quả dưới đây mô tả những lần chạy cụ thể. Chưa đo người dùng thật, độ chính xác gán nhãn hay tải đồng thời nhiều người.

## Danh sách cho khung có hàng trăm vật · 30/12/2026

Thử bằng chuột và phím thật trên một khung có 150 vật (100 Vehicle, 50 Pedestrian, có thuộc tính), dữ liệu tự tạo.

| Mục | 3D | 2D | Mặt nạ (2 mặt nạ) |
|---|---|---|---|
| Bấm vật trong cảnh thì danh sách cuộn tới thẻ | Đạt | Đạt | Chưa thử với danh sách dài |
| Tìm theo ID | Đạt | Đạt | Đạt |
| Lọc theo lớp, trạng thái, thuộc tính, cảnh chỉ hiện vật khớp | Đạt | Đạt | Chưa thử riêng |
| Ẩn, khóa, thu gọn mọi vật đang liệt kê | Đạt | Đạt | Đạt phần ẩn và khóa |
| Khóa theo lớp | Đạt | Không có nhóm lớp | Không có nhóm lớp |
| Vật bị khóa không dời, sửa, xóa được | Đạt | Đạt | Đạt |

Chọn một vật mất từ 0,03 đến 0,45 giây, ẩn hoặc khóa cả 150 vật dưới 0,45 giây, mở hết 150 thẻ dưới 1 giây. Số đo lấy trên trình duyệt không có card đồ họa và chạy nhiều bài cùng lúc. Việc 3D mở mất từ 3,5 đến 8 giây, có 150 hộp hay không cũng tương đương.

Khóa chỉ nằm trong tab đang mở, không lưu lên máy chủ, giống CVAT. Phần logic dùng chung có 246 mục đều đạt.

## Dùng thử trọn trang 2D và 2D Segmentation · 30/12/2026

Thử bằng chuột qua trình duyệt tự động trên bản thử riêng, dữ liệu giả lập, cỡ 1536x730, 1536x864 và 1366x768.

| Tìm thấy khi dùng thử | Đã sửa |
|---|---|
| Đa giác, đường, điểm, elip, hộp khối kiểu Track không hiện ở khung sau, còn báo chưa lưu | Hiện ngay khi chuyển khung |
| Đa giác không khép khi bấm lại điểm đầu, hộp khối kéo xong phải bấm thêm | Khép được, vẽ khối bằng một lần kéo |
| Nút mốc chỉ dùng được với hộp | Dùng được với mọi hình trừ thẻ khung |
| Thiếu thiết lập hiển thị của Xtreme1 | Đủ, thêm tô màu theo vật |
| Cọ không cho thấy cỡ, đa giác mặt nạ không có đường nối theo chuột, khó thấy mặt nạ đang chọn | Đã có vòng cỡ cọ, đường nối, viền trắng và tên trên ảnh |
| Mỗi nét cọ vẽ lại cả ảnh | Chỉ vẽ lại phần vừa tô. Vẽ lại cả ảnh 1920x1280 có 10 mặt nạ mất khoảng 71 ms, phần của một nét khoảng 1 ms |
| Mặt nạ mới chưa tô chặn việc lưu | Bỏ qua khi lưu |

Chạy lại đạt hết: thẻ, ẩn và khóa, Track 2D, dấu ba chấm, 150 vật ở trang 2D, danh sách mặt nạ, nộp và duyệt ở hai loại, chỉ xem, logic dùng chung 246/246.

Chưa thử: chuyển lớp mặt nạ, vì bộ lớp chung chỉ có Xe cho mặt nạ. Ảnh thật cỡ lớn chưa thử bằng tay, số đo ở trên lấy trên dữ liệu giả lập.

## Chỉnh trang gán nhãn theo góp ý của D · 30/12/2026

Thử bằng chuột qua trình duyệt tự động trên bản thử riêng, dữ liệu giả lập, cỡ màn hình 1536x864 và 1366x768.

| Phần | Kết quả |
|---|---|
| H ẩn vật đang chọn, Shift+H chỉ giữ vật đó, thẻ mở đóng riêng, chuột phải mở thẻ: 3D, 2D, mặt nạ | Đạt hết |
| Bấm chỗ trống thì bỏ chọn ở cảnh 3D, ba khung chiếu, camera nhỏ và lớn, 2D, mặt nạ. Kéo cảnh hoặc đang dùng Move thì vẫn giữ chọn | Đạt hết |
| Chữ đang nhập trong thuộc tính được giữ khi bấm ra ngoài | Đạt |
| Camera: lăn để phóng, kéo để di, bấm đúp để mở lớn, nút X góc phải | Đạt hết |
| Track có mặt ở mọi khung tới khi ra khỏi cảnh: 2D, 3D | Đạt hết |
| Nộp, tạo góp ý, trả lại, trả lời, nộp lại: 3D, 2D, mặt nạ | Đạt. Trước đó người duyệt không thấy bảng Review ở trang 3D, đã sửa |
| Logic dùng chung | 234/234 mục đạt |

Chưa thử lại trong đợt này: chế độ chỉ xem, trình gán nhãn gốc của Xtreme1, tải 30 phút.

## Thuộc tính của lớp, thứ tự trước sau và nhóm · 30/12/2026

Thử bằng chuột qua trình duyệt tự động trên bản thử riêng, dữ liệu giả lập.

| Phần | Kết quả |
|---|---|
| Quản lý khai báo năm kiểu thuộc tính, tải lại, bớt lựa chọn cũ thì báo lỗi, màn hình 390 px | 6/6 mục đạt |
| 2D: nhập thuộc tính, áp dụng từ khung này, chép, thứ tự, nhóm, hoàn tác, hộp tự tính, đổi lớp, tải lại | 27/27 mục đạt |
| Mặt nạ: thuộc tính, thứ tự, nhóm, chép, lưu riêng ghi chú không tải lại tệp | 13/13 mục đạt |
| 3D: thuộc tính, nhóm, hoàn tác, chép, hộp tự tính, tải lại | 10/10 mục đạt |
| Chạy lại các bài cũ: cột công cụ, nội suy, hai kiểu vẽ | Cột công cụ 2D 44/44, mặt nạ 24/24, 3D 23/23. Nội suy 21/21 ở 2D và 3D. Hai kiểu vẽ đạt, trừ mục “tự tính bật sẵn” không áp dụng vì việc thử được tạo ở chế độ tắt |
| Logic dùng chung | 236/236 mục đạt |
| Vẽ ngay khi mở bài lúc mạng chậm 1,2 giây | Bản trước mất 2/3 lần vì nút vẽ bật khi ảnh chưa tải xong. Đã sửa ở 2D và 3D, thử lại 2D không mất lần nào trong 6 lần. Chưa thử riêng 3D với mạng chậm |
| Trên 8190 | Khai báo thuộc tính 6/6, mặt nạ 13/13 và cột công cụ 24/24, 3D 10/10 và 23/23. 2D đạt 23 mục rồi dừng ở mục đổi lớp vì bộ dữ liệu thử ở đó chỉ có lớp Xe |

## Khung giao diện đủ công cụ, nội suy và hai kiểu vẽ · 30/12/2026

Thử bằng chuột và phím thật qua Chrome tự động, trên bản thử riêng dùng chung dữ liệu với vamdev. Dữ liệu giả lập. Đoạn #36 được thêm tư thế xe giả lập ở khung 40–43 để thử nội suy 3D.

| Phần | Kết quả |
|---|---|
| Từng nút trong cột trái | 2D 44/44, mặt nạ 24/24, 3D 23/23 mục đạt |
| Giao việc, nộp, duyệt hai vòng, nghiệm thu, trả bài | Đạt trên bố cục mới |
| Việc đã nghiệm thu, vai người duyệt trong ba trình vẽ | Chỉ còn nhóm Xem, có phần góp ý duyệt |
| Nội suy: bật, tắt, đặt mốc, bỏ mốc, sửa hộp tự tính, tách, gộp, xóa, tải lại | 21/21 mục đạt trên 2D và trên 3D |
| “Theo dõi” và “Một khung”: vẽ, chép, chuyển kiểu, gộp, tải lại | Đạt trên 2D và 3D. Hai mục báo hỏng trong lần chạy là do kịch bản thử: một câu so chữ quá rộng, một lệnh đọc gửi thiếu mã đăng nhập |
| Trình vẽ gốc của bộ dữ liệu 139 và 140 | Mở được, không lỗi. Không lưu gì trong lần thử này |
| Logic dùng chung | 212/212 mục đạt |

Chưa thử với dữ liệu thật và người gán thật. Giao diện điện thoại để sau, không chặn bản web. Trang bộ dữ liệu gốc và hai trình vẽ gốc vẫn dùng tiếng Anh.

## Kiểm tra bổ sung · Lead, đổi lớp, khóa và lỗi mạng

Kết quả này thay thế các ghi chú “chưa thử” tương ứng trong báo cáo cũ bên dưới. Đã build frontend, cập nhật frontend và nginx của vamdev, trang chính trả HTTP 200. Phần 3 chờ API đọc lại bản kê. Không gắn dữ liệu #29, #30, không thêm chức năng tải hoặc nhập JSON.

### 1. Lead

| Ca thử | Kết quả trên giao diện và máy chủ | Đánh giá |
|---|---|---|
| Tạo dự án | Bản trước tạo #32, bản sau tạo #33, đều HTTP 201. Mở thẳng bước Thành viên, Lead có vai quản lý. | Đạt |
| Cấp tài khoản | Hai lần cấp 201, mỗi bản một tài khoản. Đăng xuất 204, đăng nhập được bằng tài khoản mới, không thấy chức năng Lead. Thông tin đăng nhập lưu trong tệp thử cục bộ đã được Git bỏ qua. | Đạt |
| Email trùng | 409 INVALID_STATE. Bản đầu chỉ gợi ý kiểm tra email. Bản mới báo rõ “Email này đã được dùng”. | Đạt |
| Mật khẩu yếu | Gửi trực tiếp chuỗi ba ký tự trả 400 PARAM_ERROR. Biểu mẫu chặn trước khi gửi và ghi yêu cầu 8–64 ký tự, có chữ và số. | Đạt |
| Rút quyền Lead | Thêm người quản lý thử rồi rút vai quản lý của Lead trên từng dự án mới, mỗi thao tác 201. Đọc thành viên trả 403. Mở lại #33 báo chưa có quyền quản lý. | Đạt |
| Quyền quản lý | Không thấy nút tạo dự án hoặc cấp tài khoản. POST tạo dự án trả 403 FORBIDDEN. | Đạt |

### 2. Một vật, hai lớp và hai khung

Trên bản đầu, #379 đã đổi được lớp bằng bảng phải và T. #380 thiếu ô đổi lớp cho vật cũ. Đã thêm ô riêng cho vật đang chọn trong bảng 3D, dùng lệnh cập nhật theo track để có hoàn tác và làm lại.

| Việc | Thao tác trên bản mới | Đối chiếu sau mỗi lần lưu và tải lại |
|---|---|---|
| #379 · Hộp 2D | T đưa tiêu điểm vào ô chọn. Đổi Xe → Người đi bộ → Xe. Mỗi chiều thử Ctrl+Z và Ctrl+Shift+Z. | Đạt. PATCH 200, một nhãn, giữ nguyên mã, track và toàn bộ trường data. Đúng lớp trên 40 và 41. |
| #380 · Hộp 3D | Chép hộp từ 40 sang 41 bằng nút Chép sau. Chọn vật, đổi lớp hai chiều ở bảng phải, hoàn tác và làm lại từng chiều. | Đạt. PATCH 200, một nhãn, mã và track không đổi. Hai mốc, tọa độ, kích thước và quaternion không đổi. |

Ở cả hai trình vẽ, chọn Người đi bộ cho hộp mới rồi chọn vật lớp Xe và chuyển khung. Ô lớp cho hộp kế tiếp vẫn giữ Người đi bộ. Không thử đổi lớp mặt nạ vì danh mục chỉ cho phép Xe.

### 4. Khóa, lỗi và lưu lại

**Khóa hết hạn.** Vẽ nhưng chưa lưu, chặn gia hạn trong trình duyệt 101 giây rồi Ctrl+S. Sau đó để tab hai lấy khóa, thử xin lại ở tab đầu, đóng tab hai và xin lại lần nữa. Ở bản đầu, #386 không có nút xin lại. Đã bổ sung nút và kiểm tra phiên bản trước khi cho tiếp tục. Lần đầu #384 chưa tạo được hộp vì chưa chọn lớp nên đã chạy lại với lớp Xe.

| Việc | Sau khi hết khóa | Khi tab hai giữ khóa | Sau khi đóng tab hai |
|---|---|---|---|
| #384 · 2D | PATCH 423, chỉ xem, còn hộp và Chưa lưu | Tab hai 200, tab đầu 423 hiện tên người giữ | 200, sửa tiếp được |
| #385 · Mặt nạ | Tải mặt nạ lên trả 423 LEASE_INVALID trước PATCH, không kèm tên. Vẫn thấy mặt nạ chưa lưu. | Tab hai 200, tab đầu 423 LEASE_INVALID kèm tên | 200, vẫn còn nét cọ |
| #386 · 3D | PATCH 423, chỉ xem, còn hộp và Chưa lưu | Tab hai 200, tab đầu 423 hiện tên người giữ | 200, sửa tiếp được |

Cả ba đạt kịch bản trên. Sau khi xin lại, GET nhãn vẫn trả 0 nhãn, không tự ghi. Tab hai chỉ giữ khóa, chưa thử tab hai ghi một phiên bản khác trong đúng khoảng chờ này.

| Ca | Mã và hành vi quan sát | Đánh giá |
|---|---|---|
| Hết phiên | #387 trước sửa, #384 sau sửa. Đăng xuất token của tab vẽ 204. PATCH 401, giao diện yêu cầu đăng nhập lại, giữ hộp và Chưa lưu. | Đạt |
| Rút vai #379 | Tạm rút vai người gán tại #28 trả 201. PATCH 403, chỉ xem và giữ phần chưa lưu. Thêm lại ngay 201 và GET xác nhận vai hoạt động ở cả hai lần thử. | Đạt |
| Phiên bản cũ | #381 và #387. Hai tab duyệt vòng 1, tab đầu ghi góp ý, tab sau trả 409, hiện thông báo dữ liệu đã đổi và nút Tải lại. Mỗi việc chỉ có một góp ý. | Đạt |
| Đã nghiệm thu | #376 chỉ xem, xin khóa trực tiếp 423 TASK_ACCEPTED. | Đạt |
| Mạng khi lưu | Bản đầu #381, #382. Bản mới #387, #382, #383. Chặn trước gửi, giả HTML 502, treo 31,5 giây, bỏ phản hồi sau khi máy chủ xử lý rồi gửi lại thành công 200. Mỗi việc có năm PATCH cùng nội dung và client_op. | Đạt. Khi lỗi hiện Chưa xác nhận. Sau thành công có giờ lưu, thông báo lỗi cũ có thể còn hiện thoáng qua. |
| Nộp, góp ý, trả bài | #381 trước sửa và #387 sau sửa. Bỏ phản hồi đầu rồi gửi lại. HTTP lần lượt 200/200, 201/201, 200/200. Mỗi cặp cùng nội dung, chỉ một góp ý và một lần chuyển trạng thái. | Đạt |
| Giao việc | Mô phỏng danh sách chưa giao và chặn ghi trên giao diện, bấm gửi lại cho cùng nội dung. Thử riêng API thật #389 giữ nguyên ba người, bỏ phản hồi 200 rồi gửi lại cùng lệnh nhận 200, phiên bản chỉ tăng một lần. | Đạt qua hai phép thử, chưa thử giao lần đầu trên việc thật đang trống. |
| Đăng ký đoạn | Mô phỏng dữ liệu ở trình duyệt riêng, chặn POST trước máy chủ. Chỉ một lần gửi và có cảnh báo kiểm tra trước khi thử lại. | Đạt mô phỏng. Chưa bỏ phản hồi sau khi máy chủ đăng ký thật, chờ phần 3. |
| Xuất gói | #387 sau nghiệm thu. Bỏ phản hồi 202, kiểm tra tiến trình thật đã hoàn tất. Một POST, giao diện nhắc kiểm tra trước khi gửi lại. | Đạt cảnh báo và không tự gửi lại. |

**Đề xuất API.** Cho phép gửi client_op khi đăng ký đoạn và xuất gói, tra cứu lại kết quả theo mã thao tác. Nếu mất phản hồi chứa mã tiến trình, giao diện chưa thể xác định chắc chắn kết quả. Cảnh báo không bảo đảm chống trùng khi người dùng chủ động gửi lại.

### Hồi quy mục 9 trên bản cuối

- #379, #380, #382, #383 tải lại không đổi dữ liệu API. #382 có hai mặt nạ ở hai khung 40 và 41. #383 có một hộp. #388 vẽ mặt nạ có lỗ, PATCH 200, tải lại còn 2.216 điểm ảnh và tâm trong suốt.
- #387 đi qua nộp, góp ý, trả bài, sửa, trả lời, nộp lại, đóng góp ý và duyệt hai vòng. API trả accepted và đúng một bản nghiệm thu. #381 giữ trạng thái cần sửa. Danh sách và chi tiết #387 không tràn ngang ở 390, 1366 và 1920 px.
- **Ảnh 139 và LiDAR 140** chỉ chạy đủ trên bản cuối. Mỗi bộ mở xem khung 40, chuyển sửa, vẽ một vật vehicle, lưu 200 OK, đóng và xác nhận hết khóa. Mở lại đúng một vật đúng lớp, xóa và lưu 200 OK, đóng hết khóa, mở lại xác nhận 0 vật. Không gắn hai bộ vào dự án.
- Không đo lại tốc độ 10 hộp hoặc thử lại mọi phím và hộp thoại ngoài các ca trên. Hai dự án Lead #32, #33 và hai tài khoản thử mới được giữ lại theo phạm vi đã cấp.

Các tệp thay đổi trong lượt bổ sung gồm [LeadPanel.vue](main/src/views/vam/LeadPanel.vue), [Project.vue](main/src/views/vam/Project.vue), [CloudPanel.vue](pc-tool/src/vam/CloudPanel.vue), [VamSession.ts](pc-tool/src/vam/VamSession.ts) và báo cáo này.

---

## Kết quả trước đợt kiểm tra bổ sung

### Người dùng thấy gì khác

- **A · Hộp 2D.** Vẽ ở khung đầu. Chọn vật rồi nhấn Alt + trái/phải hoặc bấm Chép trước / Chép sau. Bỏ chọn nếu muốn chép cả khung. Nếu vật đã có ở đích thì giữ hộp đích. Muốn vẽ lại theo hình mới, chọn vật ở khung khác trong bảng phải rồi kéo. Nếu từng xóa ở khung đó, kiểm tra thông báo trước khi xác nhận lưu. Vẽ mới hoàn toàn vẫn tạo vật mới, vì hai xe cùng lớp có thể ở sát nhau.
- **A · Sửa bài.** Làm tiếp ưu tiên góp ý đang mở. Đổi lớp và trả lời trong trình vẽ. Dùng khóa của chính tab đó để lưu và nộp. Người đang gõ không phải đóng trình vẽ để đổi qua Chi tiết. Thu gọn menu ở 390 px, đổi Documentation sang Hướng dẫn và điều chỉnh nút Xin quyền sửa.
- **Đợt 2.** Mặt nạ mở vừa ảnh, cọ và tẩy trên một hàng. Chọn vật đã có để vẽ ở khung khác. Mỗi mặt nạ lưu riêng theo khung, liên kết bằng cùng mã vật. Hộp 3D vẫn kéo khít theo điểm, có cảnh báo hộp nhỏ, thanh khung và nút chép, bảng phải, giờ lưu, nộp và phím tắt. Giữ phím 1–6 cho góc nhìn 3D để tránh xung đột. Chọn lớp 3D ở bảng phải.
- **Đợt 3.** Chọn danh sách chờ theo vòng. Bấm vật hoặc vị trí trống để nhập góp ý ngay bên phải. Trình vẽ dùng tọa độ ảnh gốc hoặc mẫu LiDAR thật. Chọn góp ý để đến khung và chọn vật nếu còn nhãn. Đóng hoặc mở lại góp ý, trả bài kèm lý do, duyệt rồi chuyển bài. Người duyệt chỉ xem nhãn.
- **Đợt 4.** Tại Quản lý dự án, chọn dự án rồi bấm Mở dự án. Thêm người, đọc bộ và chọn lớp, đăng ký đoạn, chia khoảng khung theo loại nhãn, giao nhiều việc, theo dõi, chọn bản nghiệm thu và xuất ZIP. Chỉ đọc tên người phụ trách khi mở từng việc. Lead có đường dẫn thẳng đến bước thành viên sau khi tạo dự án.

## Số đo và cách đọc

| Kịch bản | Trước | Sau | Đối chiếu |
|---|---:|---:|---|
| 10 hộp 2D, gồm chuyển khung | 6,128 giây | 4,191 giây | Số đo đợt 1, 30 lần bấm còn 10 lần kéo. [Phương pháp và giới hạn](KIEM_TRA_GIAO_DIEN_DOT_1.md). Không ghi lại vào các việc ngoài phạm vi lượt này. |
| Một mặt nạ có lỗ | #350 · 343 ms | #353 · 284 ms | Tạo mặt nạ, cọ 56, tẩy 18 tại cùng vị trí tương đối. Sau tải lại cùng 2.216 điểm ảnh có màu, tâm trong suốt. |
| Kéo khít một hộp 3D | #351 · 815 ms | #354 · 664 ms | Cùng cụm điểm, dịch vùng kéo theo bố cục. Bản trước cần chọn lớp, bản mới tự chọn khi có một lớp. |

Thời gian mặt nạ và 3D tính từ khi giao diện đã sẵn sàng đến thao tác cuối, chưa gồm lưu và tải lại. Mỗi bên một lần chạy. Tốc độ máy, trình duyệt và công việc nền ảnh hưởng kết quả. Chưa thể kết luận mức tăng năng suất của nhóm.

## Bằng chứng kiểm tra

**A1.** #367 vẽ một hộp, hoàn tác, làm lại và chép ba lần. Sau lưu và tải lại, API trả đúng một nhãn và bốn mốc 40–43. Chép ngược vào khung đã có không nhân đôi. Xóa riêng 42 cho `excluded_frames=[42]`, chép lại có hộp thoại xác nhận trước khi ghi. Sau xác nhận trở lại một nhãn, bốn mốc. #370 chọn vật có sẵn rồi vẽ tay được một nhãn với hai mốc 40 và 41.

**A2–A5.** #367 trả bài, trả lời trong trình vẽ rồi nộp lại và nghiệm thu. #359 bấm Làm tiếp không truyền số khung, đến đúng khung 41 có góp ý. Bộ thử chỉ có một lớp Xe nên chưa xác nhận đổi qua lại hai lớp thật.

**Đợt 2.** #359 tô ở 40, chọn vật rồi tô ở 41. API trả hai mặt nạ cùng mã vật sau tải lại. #360 kéo hộp, chép sang khung kế, nộp, nhận góp ý, sửa thêm khung 42, trả lời và nộp lại. Sau cùng một vật có ba mốc 40, 41, 42. Khi đo Ctrl+Z quá sớm từng thấy bộ đếm chưa đổi. Kiểm tra lại sau khi hoàn tất kéo ở 42 cho kết quả 1 → 0 → 1. Bảng bên phải đã bổ sung cập nhật theo sự kiện thêm và xóa.

**Đợt 3.** Bản đầu báo nhầm bài đã thay đổi vì tải góp ý trước phiên bản nhãn. Đã sửa và chạy lại. #370, #368, #369 lần lượt là hộp 2D, mặt nạ, hộp 3D. Bấm vật đặt con trỏ vào ô nhập, gửi đúng mã nhãn. Ctrl+S của người duyệt không phát lệnh sửa nhãn. Khi còn góp ý mở, Chuyển vòng 2 bị khóa. Ba bài đều trả lại, trả lời, nộp lại, đóng góp ý và qua hai vòng. #370 có thêm mốc 42. #369 sau trả bài vẫn có hai mốc, chưa dùng lần này làm bằng chứng thay đổi hình học 3D. Thử thêm vị trí trống ở #370 từ điểm màn hình (600, 365) lưu (347, 203) trên ảnh FRONT. #369 lưu vị trí điểm x ≈ 17,621, y ≈ −3,246, z ≈ 1,900. Đã đóng cả hai góp ý này trước khi duyệt.

## Ma trận kiểm tra theo mục 9

| Lần kiểm tra | 1. Build và truy cập | 2. Hình sau tải lại | 3. Hai tab | 4. Mất phản hồi | 5. Quy trình | 6. Luồng gốc |
|---|---|---|---|---|---|---|
| A | Thành công, HTTP 200 | #367 và #370. Đã lấy mẫu mặt nạ #350, 3D #351 | #367 tab sau chỉ xem | #367 gửi lại cùng nội dung, một vật | #367 nghiệm thu, chặn duyệt khi có góp ý | Chưa chạy tại mốc A |
| 2 | Thành công, HTTP 200 | Đối chiếu #367, #350, #351. Vẽ thêm #353, #354, #359, #360 | #359, #360 chỉ xem ở tab sau | #359 và #360 mỗi lần hai PATCH giống nhau, không trùng | #359, #360 nghiệm thu, trả bài từ Chi tiết | Chưa chạy tại mốc 2 |
| 3 | Build lại sau sửa thứ tự tải, HTTP 200 | Tải lại #367, #350, #351. Chuẩn bị #368–370 để duyệt | Thử khi chuẩn bị #368 và #369 trước bản sửa thứ tự tải | #368 và #369 nhận lại đúng gói gốc khi chuẩn bị | #368–370 nghiệm thu trong trình vẽ, đã kiểm tra trạng thái khóa duyệt | Bộ 129 mở xem được. Modify trả PARAM_ERROR. Đã xử lý ở đợt 4 |
| 4 | Lần đầu vướng cú pháp khi đóng gói trang dự án. Đã sửa, build lại và nhận HTTP 200 | #367, #350, #351 khớp sau tải lại. #373 giữ bốn mốc | #373 tab sau chỉ xem | #373 hai yêu cầu giống nhau, một nhãn | #373 trả bài, nộp lại, chốt hai vòng và xuất gói | Bộ 129 mở, vẽ một hộp, hoàn tác về trống, Ctrl+S gửi HTTP 200, đóng và xác nhận nhả khóa |

Để thử mất phản hồi, trình duyệt cho máy chủ xử lý PATCH đầu rồi bỏ phản hồi. Nhấn lưu lần nữa, so sánh toàn bộ hai nội dung gửi đi và đọc lại nhãn. Đây là tình huống máy chủ có thể đã ghi. Chưa thử ngắt kết nối vật lý. Khi kiểm thử chuyển bài, có lượt chặn điều hướng ở trình duyệt để tránh mở việc ngoài danh sách cho phép. Kết luận nộp, trả và nghiệm thu dựa trên trạng thái API, không dựa vào nút hoặc trang chuyển tiếp.

## Quản lý dự án

- #26 thêm ba vai trò. Trước khi gắn 129 và 130 đã đọc mã tệp cho ảnh, điểm và hiệu chuẩn của đủ bốn khung. Tải lại sau khi gắn rồi đăng ký đoạn #33. API trả 202 và tiến trình trả hoàn tất 100%. Tạo và giao #373, #374, #375 theo thứ tự. Đối chiếu cả ba ở trạng thái Đang gán. Đã mở tên người phụ trách từ một dòng cụ thể.
- Tạo bản nghiệm thu từ #373 để thử bước xuất. Tiến trình xuất hoàn tất 100%. Trình duyệt tải xong ZIP 2.277 byte, HTTP 200, đầu tệp PK. Chưa đối chiếu từng tệp con với nhãn nguồn.
- Không cần quyền Lead cho bước trên. Việc tạo dự án, cấp tài khoản và chuyển trang sau tạo dự án **chưa thử**, vì không có tài khoản Lead.

## Chạy lại trên bản cuối

| Nội dung | Kết quả quan sát |
|---|---|
| Đóng gói | Đã chạy build frontend, cập nhật riêng frontend rồi khởi động lại nginx theo mục 9. Trang chính HTTP 200. Có cảnh báo Node 16 từ một số phụ thuộc và cảnh báo kích thước gói. Không nâng phiên bản thư viện. |
| Đợt 1 · Đăng nhập, danh sách | Bấm tại 6%, 25%, 72%, 95% chiều cao ô mật khẩu đều đặt con trỏ vào ô. Từ danh sách, một lần bấm mở được #371 trong tab mới ở chế độ sửa. Kiểm tra lại Làm tiếp ở #376 bằng đăng nhập giao diện thật. |
| Đợt 1 và A · 2D | #376 kéo một lần, Ctrl+Z về 0 và hết Chưa lưu. Làm lại, chép sang ba khung, Ctrl+S và tải lại. API một vật với 40, 41, 42, 43. T đưa tiêu điểm vào ô đổi lớp. Làm tiếp mở đúng khung và chọn hộp được góp ý. |
| Mặt nạ | #371 cọ, tẩy, hoàn tác và làm lại, chọn vật ở khung khác. Hai nhãn cùng mã vật tại 40 và 41 qua tải lại. #350 tâm trong suốt, 2.216 điểm ảnh. #350 và #353 có cùng dữ liệu và SHA-256. Lăn chuột trên #353 đổi chiều rộng hiển thị từ khoảng 899 sang 1.058 px, ảnh gốc 640 × 400. |
| Hộp 3D | #372 kéo khít, hoàn tác về 0 rồi làm lại về 1. Sau chép và tải lại có hai mốc. Khi sửa bài thêm mốc 42, vẫn một vật. #351 và #354 bằng nhau toàn bộ trường dữ liệu gồm kích thước, tâm, quaternion. Kích thước làm tròn 4,467 × 1,971 × 1,532 m. |
| Khóa và gửi lại | Tab thứ hai chỉ xem với #371, #372, #376. Mở thêm tab #353 hiển thị tên người đang giữ khóa và đủ chữ Xin quyền sửa. Ở cả ba bài thử ghi, sau khi bỏ phản hồi, PATCH lần hai trùng từng byte với lần đầu, không nhân đôi nhãn. |
| Nộp và duyệt | #371, #372, #376 đều qua gán → nộp → góp ý trên vật → trả bài → sửa và trả lời bằng tab đang giữ khóa → nộp lại → đóng góp ý → duyệt hai vòng → nghiệm thu. Mỗi bài đều kiểm tra nút duyệt bị vô hiệu khi có góp ý mở. Gửi sau lưu bằng Ctrl+Enter rồi xác nhận. Có kiểm tra chuyển trang về danh sách khi hết việc duyệt trên phiên đăng nhập giao diện #376. |
| Bố cục | Đã xem ảnh chụp các trình vẽ ở 1366 × 768 và 1920 × 1080. Danh sách và trang chi tiết #370 không tràn ngang ở hai kích thước trên và 390 × 844. Màn hình nhỏ một nút menu. Chưa rà hết mọi hộp thoại và mọi tổ hợp phím. Tên dữ liệu gốc, mã vật, tên camera và chữ trong ảnh giả lập được giữ nguyên. |
| Luồng gốc | Bộ ảnh 131 khi chưa gắn dự án. Từ xem sang sửa, tạo một hộp, hoàn tác về không, lưu trả HTTP 200 và mã OK. Đóng trình vẽ và đọc lại thấy không còn khóa. Chưa thử riêng luồng gốc LiDAR hoặc lưu nhãn gốc khác rỗng. |
| Quản lý | #27 thêm ba người thử, đọc đủ 12 liên kết tệp trước khi gắn 131 và 132. Đóng tab sau khi gắn, mở tab mới cùng hồ sơ, khôi phục bản kê, đăng ký đoạn #34, tạo và giao #376–378. Đối chiếu cả ba chuyển sang Đang gán. Sau nghiệm thu #376, xuất nhận 202, theo dõi đến 100%, tải ZIP HTTP 200, 2.280 byte. Danh mục gồm manifest.json, frames.jsonl, history.jsonl và labels.jsonl. |

### Trạng thái dữ liệu sau thử

- #25 đã nghiệm thu các việc #359, #360, #367–372. Giữ các nhãn đo ở #350, #351, #353, #354.
- #26 và #27 đã gắn bộ thật trong môi trường thử. #373 và #376 đã nghiệm thu để xuất. #374, #375, #377, #378 đã giao, chưa gán nhãn trong lượt này. Không xóa dữ liệu thử.
- Kịch bản gán, duyệt và quản lý dùng dữ liệu thật trên máy thử. Khi đăng nhập riêng bằng cookie để kiểm thử trình vẽ, chuyển về trang chính có thể hiện đăng nhập. Đã thử lại #376 bằng đăng nhập qua giao diện để xác nhận trường hợp quay về danh sách. Chưa xác nhận mọi lần tự mở bài kế tiếp bằng một trang đích thật.

## Giới hạn và đề xuất API

1. Bản kê khung dùng bộ nhớ cục bộ theo tài khoản và dự án, chỉ giữ mã, ánh xạ và cấu hình, không lưu đường dẫn tệp có chữ ký. Đã thử tải lại và đóng mở tab. Chưa tắt hẳn trình duyệt rồi khởi động lại trên cùng hồ sơ. Nếu mất bộ nhớ trước khi đăng ký, không thể dựng lại danh sách khung bằng API gốc sau khi gắn. Cần API VAM cho quản lý đọc lại các bộ đã gắn, danh sách khung, data_id và file_id kèm loại cảm biến.
2. Bổ sung danh sách đoạn theo dự án. Trên phiên trình duyệt mới, đã thử chọn #27 từ trang quản lý, thấy cảnh báo thiếu bản kê rồi nhập mã #34 và đọc lại đủ 4 khung. Có thể nhập mã đoạn đã biết và đọc `GET /sequences/{id}/meta`. Màn hình chuẩn bị hỗ trợ ảnh một camera FRONT, LiDAR TOP tùy chọn, tên khung dạng số và khoảng thời gian đều. Cần API mô tả cảm biến, thời gian từng khung và kiểm tra trước khi gắn để mở rộng ngoài bộ mẫu.
3. Bổ sung khóa chống lặp và tra cứu kết quả cho tạo việc, gắn bộ và xuất gói. Hiện lệnh giao có `client_op` và `task_rev`, có thể gửi lại cùng nội dung. Lệnh tạo việc không tự gửi lại khi chưa rõ kết quả. Hãy đối chiếu danh sách trước khi tạo tiếp. Chưa thử ép lỗi giữa lô giao hoặc mất mạng khi đăng ký và xuất. Các tiến trình mẫu đều đã hoàn tất khi kiểm tra, chưa quan sát được hàng đợi kéo dài.
4. Chưa có bằng chứng cho mọi nhánh lỗi 401/403/409/423, hết hạn khóa sau 90 giây, chuyển lớp giữa hai lớp, hộp nhỏ thực tế hoặc nhiều camera. Chưa kiểm thử với tài khoản Lead. Không làm tự lưu và so sánh xung đột theo phạm vi. Không thay backend, dữ liệu hạ tầng hay cơ chế cấp quyền.

## Tệp đã sửa hoặc thêm

Đối chiếu với bản sao ngay trước A, bỏ qua node_modules và dist. Tất cả đường dẫn dưới đây tính từ code/vam/frontend.

- [KIEM_TRA_GIAO_DIEN.md](KIEM_TRA_GIAO_DIEN.md)
- [image-tool/src/businessNew/components/Header/useHeader.ts](image-tool/src/businessNew/components/Header/useHeader.ts)
- [image-tool/src/businessNew/vam/VamFrames.vue](image-tool/src/businessNew/vam/VamFrames.vue)
- [image-tool/src/businessNew/vam/VamMask.vue](image-tool/src/businessNew/vam/VamMask.vue)
- [image-tool/src/businessNew/vam/VamPanel.vue](image-tool/src/businessNew/vam/VamPanel.vue)
- [image-tool/src/businessNew/vam/VamSession.ts](image-tool/src/businessNew/vam/VamSession.ts)
- [image-tool/src/businessNew/vam/VamStatus.vue](image-tool/src/businessNew/vam/VamStatus.vue)
- [image-tool/src/package/image-editor/ImageView/utils/handleDrawCmd.ts](image-tool/src/package/image-editor/ImageView/utils/handleDrawCmd.ts)
- [image-tool/src/package/image-editor/common/DataManager.ts](image-tool/src/package/image-editor/common/DataManager.ts)
- [image-tool/vite.config.ts](image-tool/vite.config.ts)
- [main/public/huong-dan.html](main/public/huong-dan.html)
- [main/src/layouts/default/header/index.vue](main/src/layouts/default/header/index.vue)
- [main/src/layouts/default/menu/UserPanel.vue](main/src/layouts/default/menu/UserPanel.vue)
- [main/src/router/routes/modules/vam.ts](main/src/router/routes/modules/vam.ts)
- [main/src/views/vam/LeadPanel.vue](main/src/views/vam/LeadPanel.vue)
- [main/src/views/vam/MyTasks.vue](main/src/views/vam/MyTasks.vue)
- [main/src/views/vam/Project.vue](main/src/views/vam/Project.vue)
- [main/src/views/vam/TaskReview.vue](main/src/views/vam/TaskReview.vue)
- [main/src/views/vam/catalogue.ts](main/src/views/vam/catalogue.ts)
- [pc-tool/src/components/Editor/index.vue](pc-tool/src/components/Editor/index.vue)
- [pc-tool/src/components/Editor/main.vue](pc-tool/src/components/Editor/main.vue)
- [pc-tool/src/components/Header/index.vue](pc-tool/src/components/Header/index.vue)
- [pc-tool/src/components/Layout/index.vue](pc-tool/src/components/Layout/index.vue)
- [pc-tool/src/components/MainView/Info.vue](pc-tool/src/components/MainView/Info.vue)
- [pc-tool/src/components/MainView/index.vue](pc-tool/src/components/MainView/index.vue)
- [pc-tool/src/components/MainView/setting.vue](pc-tool/src/components/MainView/setting.vue)
- [pc-tool/src/components/SideView/useSideView.ts](pc-tool/src/components/SideView/useSideView.ts)
- [pc-tool/src/packages/pc-editor/common/ActionManager/action/create.ts](pc-tool/src/packages/pc-editor/common/ActionManager/action/create.ts)
- [pc-tool/src/pages/vam.ts](pc-tool/src/pages/vam.ts)
- [pc-tool/src/vam/CloudPanel.vue](pc-tool/src/vam/CloudPanel.vue)
- [pc-tool/src/vam/VamSession.ts](pc-tool/src/vam/VamSession.ts)
- [pc-tool/vite.config.ts](pc-tool/vite.config.ts)
- [shared/Review.vue](shared/Review.vue)
- [shared/work.ts](shared/work.ts)
