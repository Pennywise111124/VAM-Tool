# 19 · Triển khai và vận hành

[Mục lục](../README.md)

## Bản triển khai của nhóm

Dùng đúng hai image frontend và backend đã build từ mã nhóm theo [mục 17](../00_Dung_chung/17_Moi_truong.md). Ghi mã commit, nhãn image và digest thực tế. Lưu mẫu cấu hình đã bỏ bí mật. Không dùng tag của bản phát hành gốc để nhận diện bản VAM đã sửa.

| Bước | Thực hiện | Bằng chứng trước khi mở cho nhóm |
|---|---|---|
| 1. Tách môi trường | Đặt tên dự án Compose và vùng lưu riêng cho phát triển, thử nghiệm và máy nhóm. Kiểm tra bản sao có thể phục hồi | Tên DB, bucket, volume và máy đích không trùng môi trường khác |
| 2. Mạng | Chỉ cho thiết bị được cấp quyền truy cập Nginx qua HTTPS trên mạng riêng. Compose trong repo mới phục vụ HTTP, nên phải thêm HTTPS trước khi dùng dữ liệu thật. Đổi `VAM_BIND` chỉ mở cổng, không tạo HTTPS. Bỏ cổng công khai của MySQL, Redis, MinIO, backend, frontend và dịch vụ mô hình | Hai máy được phép truy cập. Người ngoài phạm vi bị từ chối ở TC-47 |
| 3. Khởi động | Kiểm tra DB, Flyway, Redis, kho tệp, backend, frontend và Nginx. Xác minh đường dẫn `/`, `/tool/image`, `/tool/pc` và `/api/`. Kiểm soát cả tải tệp qua `/minio/`. Chỉ cập nhật sau khi cả hai job backend và frontend ở tab Actions đều đạt | Mã build đang phục vụ đúng phiên bản. Người không có quyền không lấy được tệp qua đường dẫn cũ |
| 4. Kiểm tra dữ liệu | Nạp cảnh được phép dùng, mở khung từ hai thiết bị, ghi một hộp, thử lưu bản cũ, duyệt và xuất | Ảnh, LiDAR và nhãn đúng khung, không lẫn dự án. Đọc lại sau khởi động lại |
| 5. Phát hành | Giữ bản tốt gần nhất cùng schema tương thích, thời điểm triển khai và người phụ trách | Biên bản có [phiếu QA](../09_QA/Mau_nghiem_thu.csv), lỗi còn mở và đường quay về bản trước |

## Cổng kiểm tra trước khi dùng dữ liệu thật

- Cơ sở dữ liệu tạo trước 01/01/2027 thì kiểm tra riêng tài khoản quản trị mặc định của Xtreme1 đã khóa chưa. `Z__Lock_default_admin.sql` chỉ chạy khi MySQL khởi tạo lần đầu.
- Thay thông tin đăng nhập mặc định bằng bí mật riêng của môi trường, đồng bộ phía ứng dụng và dịch vụ. Chỉ mở sau khi xác nhận chính sách tạo tài khoản ở [mục 20](20_Bao_mat.md). Môi trường thử dùng dữ liệu tự tạo trong thời gian chờ.
- [Compose gốc](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/docker-compose.yml) có giá trị `xtreme1:download`. Không lấy cấu hình này làm bằng chứng bucket hiện đang công khai hay riêng tư. Tạo bucket riêng tư cho VAM, kiểm tra cả chính sách trên bucket đã tồn tại. Tắt quyền đọc và liệt kê ẩn danh. Kiểm tra bằng tệp mẫu trên máy thử trước khi nạp dữ liệu thật.
- Trình vẽ lấy byte từ `GET /api/vam/v1/sequences/{s}/files/{key}`. Server đối chiếu key với đoạn, nhiệm vụ, khung, cảm biến, thành viên hiện hành và phạm vi giao. Không nhận đường dẫn tệp tùy ý. Không công bố link MinIO cho dữ liệu cần thu hồi quyền ngay. Kiểm tra đường proxy `/minio/` và các đường cấp URL cũ.
- Tệp truyền qua backend. Đặt chính sách cache riêng tư, tránh lưu bản sao trong bộ nhớ đệm dùng chung. URL ký sẵn dù chỉ 5 phút vẫn có thể dùng đến khi hết hạn. Chỉ cân nhắc chuyển hướng cho loại tài nguyên chấp nhận khoảng trễ thu hồi. Trong TC-47, thử lần tải mới sau khi thu hồi quyền, tách khỏi dữ liệu đã tải về máy trước đó.

## Dự toán và đo thực tế

TC-20 kiểm tra 5 người làm 5 việc trong 30 phút. TC-45 đo riêng 5 người trong 10 phút và tải giả lập 10, 50, 100 phiên. Dùng máy phát tải riêng, việc độc lập, tách yêu cầu bị chặn có chủ đích. Đo p95 lưu từng lượt, tỷ lệ lỗi, CPU, RAM, thời gian chờ khóa MySQL, đọc MinIO và dung lượng truyền. Với 100 phiên, mục tiêu p95 dưới 500 ms và không lỗi. Chưa có số đo tải tương ứng cho bản VAM tích hợp Xtreme1.

| Tải giả lập 100 phiên | Lưu mỗi phiên | Chuyển khung mỗi phiên | Tổng lưu/giây | Khung/giây | Dữ liệu điểm |
|---|---|---|---|---|---|
| Chuẩn cho TC-45 | 10 giây/lần | 5 giây/lần | 10 | 20 | 128 Mbps |
| Đỉnh, báo riêng | 10 giây/lần | 1 giây/lần | 10 | 100 | 640 Mbps |

Tính với 800.000 byte/khung, nhân số khung/giây và 8 bit/byte. Chưa gồm ảnh, giao thức và lưu nhãn. Sau làm nóng, một lượt 600 giây ở mức chuẩn có 6.000 lần lưu và 12.000 lần chuyển khung theo lịch. Mức đỉnh có 60.000 lần chuyển khung. Phân bố thời điểm bắt đầu đều giữa các phiên. Ghi số lệnh dự kiến, thực gửi, hoàn tất và lỗi. Không kết luận đạt nếu bộ tạo tải không phát đủ lịch. Dữ liệu đọc lại phải khớp từng nhiệm vụ. Không trộn p95 của hai mức.

## Phục hồi

Dừng ghi và tác vụ nền khi tạo mốc sao lưu nếu hệ thống chưa có cơ chế chụp nhất quán. Sao lưu MySQL cùng các phiên bản đối tượng MinIO được tham chiếu. Khôi phục vào môi trường tách biệt, làm mới cache và buộc đăng nhập lại để không khôi phục khóa sửa đã hết hiệu lực. Kiểm tra 5 loại nhãn, lịch sử và quyền rồi mới mở ghi.

[sao_luu.py](../../code/tools/sao_luu.py) làm việc này cho một bản chạy bằng Docker Compose. Máy chạy lệnh cần Python và Docker, không cần cài thêm thư viện.

| Việc | Lệnh, chạy tại gốc repo |
|---|---|
| Sao lưu | `python code/tools/sao_luu.py sao-luu <dự án Compose> <thư mục ngoài repo>` |
| Xem số lượng và kiểm tra bản sao lưu còn nguyên | `python code/tools/sao_luu.py kiem-tra <bản sao lưu>` |
| Khôi phục vào máy trống | `python code/tools/sao_luu.py khoi-phuc <bản sao lưu> <dự án Compose đích>` |

- **Sao lưu** không cần dừng máy chủ. Cơ sở dữ liệu được đọc tại một thời điểm, kho tệp đọc ngay sau đó. Tệp đã gắn vào nhãn không bị ghi đè hay xóa nên luôn có trong bản sao lưu. Tránh lúc đang nạp hoặc xuất dữ liệu, vì việc dở dang được chụp nguyên trạng thái dở dang.
- **Mỗi bản** là một thư mục, có `manifest.json` ghi thời điểm, image máy chủ, phiên bản migration, số dòng từng bảng, số tệp và mã SHA-256.
- **Khôi phục** dừng backend của máy đích, nạp vào chỗ tạm rồi so số dòng, nội dung từng bảng và từng tệp với bản sao lưu. Khớp hết mới thay dữ liệu của máy đích và xóa phiên đăng nhập, khóa sửa, Redis. Lỗi trước bước thay thì dữ liệu cũ còn nguyên và backend chạy lại. Lệnh bị ngắt ngang thì chưa bật backend. Bật lại MinIO nếu đang dừng rồi chạy lại với `--ghi-de`, lệnh dọn phần dở trước khi nạp. Ổ đĩa máy đích cần đủ chỗ cho cả dữ liệu cũ lẫn mới. Mọi người đăng nhập lại.
- **Máy đích** phải đang chạy mysql, redis, minio và dùng cùng image máy chủ, hoặc bản mới hơn. Lệnh từ chối khi thấy máy đích đã có tài khoản, dự án, dataset hoặc tệp trong kho mà cơ sở dữ liệu không trỏ tới, ví dụ khi chỉ cài lại MySQL, nhưng không nhận ra mọi loại dữ liệu, nên vẫn phải tự kiểm tra máy đích trống. Thêm `--ghi-de` sẽ thay hết dữ liệu ở máy đích, chỉ dùng sau khi `kiem-tra` đạt.
- **Trước khi nâng cấp** máy chung, dừng backend rồi sao lưu. Muốn quay lại thì dùng image cũ cùng bản sao lưu đó với `--ghi-de`.
- **Nơi giữ** là ổ đĩa khác, chỉ người vận hành mở được, vì trong bản có mật khẩu dạng băm và dữ liệu gốc. Tệp `.env` không nằm trong bản sao lưu, cần giữ riêng.

## Trực vận hành

| Dấu hiệu | Xử lý đầu tiên | Xác nhận hồi phục |
|---|---|---|
| Nạp đứng | Xem tiến độ worker, dung lượng và mã lỗi. Dừng công bố đoạn chưa đủ | Không sinh hai đoạn khi chạy lại |
| Lưu chậm | Xem p95, chờ khóa, hàng đợi và mạng. Tạm ngừng lô AI nếu cần | Chạy lại tải tương đương, đối chiếu số ghi |
| Thiếu nhãn | Dừng ghi việc liên quan, giữ log và bản gần nhất | Đối chiếu bản nghiệm thu và sự kiện trước mở lại |
| Bản mới lỗi | Dừng nhận việc mới, quay lại bộ mã và schema tương thích | Kiểm tra đăng nhập, đọc, lưu, duyệt và xuất |

Mỗi ngày sao lưu nhất quán cơ sở dữ liệu và tệp có phiên bản sang vị trí độc lập có kiểm soát truy cập. Mỗi bản ghi thời điểm, mã ứng dụng, manifest và kết quả xác minh. Thử khôi phục vào môi trường trống, so tệp, nhãn, quyền và lịch sử. TC-46 đặt mục tiêu phục hồi trong 1 giờ. NFR-05 cho phép mất tối đa 24 giờ dữ liệu. Đo riêng hai khoảng này.
