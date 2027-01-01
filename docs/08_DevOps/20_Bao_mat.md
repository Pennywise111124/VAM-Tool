# 20 · Quản lý truy cập, dữ liệu và giấy phép

[Tất cả vai trò](../README.md) · [Thư mục này](README.md)

## Phân loại trước khi chia sẻ

| Nhóm | Ví dụ | Cách quản lý |
|---|---|---|
| Mẫu tự tạo | Tọa độ giả, ba khung thử, lớp mẫu | Có thể lưu cùng kiểm thử sau khi rà nội dung |
| Dữ liệu được cấp quyền | Ảnh, LiDAR, bản đồ, nhãn dẫn xuất | Chỉ trong vùng dự án được phép, kiểm tra quyền trước khi đưa vào demo, bản sao hoặc dịch vụ AI |
| Thông tin vận hành | Log, tên tài khoản, nhận xét | Giới hạn người xem, bỏ nội dung nhạy cảm khỏi báo cáo |
| Bí mật | Mật khẩu, khóa phiên, token | Cấu hình ngoài Git, tách theo môi trường, thu hồi khi có nguy cơ lộ |

## Vòng đời tài khoản

1. Quản lý xác nhận dự án, vai trò, thời hạn, quyền sử dụng dữ liệu và thiết bị. Ghi người cấp, ngày cấp và căn cứ. Dùng tài khoản Xtreme1 và kiểm tra hiệu lực phiên ở máy chủ theo mục 08, không lưu mật khẩu trong tài liệu.
2. Xác minh quyền ở máy chủ với từng API, tệp, tiến trình, lịch sử và bản xuất. Một liên kết đến ảnh không thay thế quyền của tài khoản. Cấm tự duyệt ngay cả sau đổi vai.
3. Khi chuyển dự án, thu hồi vai cũ, phiên và khóa, chuyển việc còn dang dở có lịch sử. Khi rời nhóm, thu hồi cả quyền mạng riêng, quyền dữ liệu và bản sao cục bộ theo quy định đã thống nhất.
4. Rà định kỳ tài khoản còn hoạt động, các lần tải gói và thay đổi quyền. Xác minh người không còn quyền bị từ chối khi mở lại liên kết cũ.

## Cấp tài khoản và giới hạn quản trị

1. Trên máy chung, đặt `auth.register.enabled=false` và kiểm tra cờ trước mọi thao tác tạo người dùng, cấp token hay phát sinh ghi khác. Khi tắt, cả giao diện và API đăng ký đều từ chối. Đối chiếu số tài khoản trước và sau bằng dữ liệu giả. Đây là điều kiện cần kiểm chứng trên bản build.
2. Lead chốt ngày 29/12/2026: chỉ Lead được tạo dự án và cấp tài khoản. Riêng khi mở dữ liệu từ trang Datasets, máy chủ tự tạo một dự án cho bộ đó, chủ bộ dữ liệu và các Lead làm quản lý. Người vận hành ghi email của Lead vào biến `VAM_LEADS` trên máy chủ, không có API nào đổi được danh sách này. Lead gọi `POST /api/vam/v1/accounts`, máy chủ kiểm tra trùng, dùng dịch vụ tạo người dùng của ứng dụng và ghi nhật ký mã người cấp cùng mã tài khoản, không ghi mật khẩu. Gửi thông tin khởi tạo qua kênh riêng. Lead không vì thế mà đọc được dự án mình không tham gia. Trên web, Lead cấp tài khoản ở trang **Accounts**. Mật khẩu Lead đặt chỉ là mật khẩu tạm. Người nhận phải chọn mật khẩu riêng rồi máy chủ mới cấp phiên đầu tiên. Tài khoản có trước V13 không bị bắt đổi.
3. Tắt thao tác xóa người dùng trong luồng thông thường. Chỉ quản trị hệ thống được phép xử lý `POST /api/user/delete`. Bốn vai nghiệp vụ, kể cả quản lý dự án, không tự có quyền quản trị. Khi chưa có cơ chế xác định quản trị viên, từ chối thao tác này. Ưu tiên vô hiệu hóa và chuyển giao nhiệm vụ để giữ lịch sử.
4. Kiểm tra cả đăng ký, quản trị tài khoản và truy cập tệp theo TC-02 và TC-47. Không dùng tài khoản thật để thử thao tác xóa.

## Đăng xuất và thu hồi quyền

[UserTokenUseCase](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/java/ai/basic/x1/usecase/UserTokenUseCase.java) kiểm tra token còn tồn tại trước khi đọc nội dung phiên. Khi triển khai đăng xuất, vô hiệu hóa chính phiên hiện hành ở máy chủ, thu hồi khóa do phiên đó giữ, sau đó xóa thông tin phiên và dữ liệu hiển thị trên thiết bị. Rà các log lỗi liên quan tới token để không ghi cả một phần chuỗi bí mật.

Thử với hai phiên độc lập của cùng người dùng. Đăng xuất ở A rồi kiểm tra cả API gốc, nhiệm vụ VAM và tệp dự án của A. B vẫn phải kiểm tra quyền khi đọc và phải xin khóa mới nếu muốn sửa. Khi thu hồi thành viên khỏi dự án, cả A và B đều mất quyền đối với dự án đó. Ghi kết quả ở TC-01 và TC-02.

## Sổ nguồn và giấy phép

**D-05 được Lead duyệt ngày 29/12/2026.** Trong PoC nội bộ, cho phép hai dịch vụ [MySQL Community](https://www.mysql.com/products/community/) (GPL) và [MinIO](https://github.com/minio/minio/blob/master/LICENSE) (AGPLv3) chạy riêng, giữ nguyên mã. Đây là quyết định về tiêu chí NFR-07 trong nhóm. Vẫn phải tuân thủ giấy phép thực tế. Khi sửa dịch vụ, thay cách phân phối hoặc mở rộng ngoài PoC, rà lại trước khi dùng.

Mã nhóm viết và thư viện đóng gói trong image frontend hoặc backend phải có giấy phép MIT, Apache 2.0, BSD hoặc được duyệt riêng. Tách mã nguồn, image nền, dịch vụ, dữ liệu và trọng số mô hình. Ghi tên, phiên bản, mã băm, nguồn, tệp LICENSE và NOTICE nếu có, cách dùng, thay đổi, người duyệt và ngày.

**Riêng JDBC.** [pom.xml](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/pom.xml) khai báo `mysql-connector-java`. Đây là thư viện ứng dụng. Xem phiên bản thực tế bằng cây phụ thuộc Maven và đối chiếu JAR trong image. Đọc giấy phép đi kèm đúng bản, kể cả điều kiện Universal FOSS Exception nếu có. Không suy rộng ngoại lệ cho máy chủ sang driver. Khi chưa đủ bằng chứng, TC-48 ghi “Bị chặn”. Khi thành phần vi phạm quy định và chưa được duyệt riêng, ghi “Không đạt”.

| Hạng mục | Việc phải kiểm trước tích hợp |
|---|---|
| Xtreme1 v0.9.3 | Đối chiếu [LICENSE.txt](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/LICENSE.txt) của tag và các tệp đi kèm. Ghi riêng từng gói frontend, backend, thư viện và image triển khai |
| Mã căn hộp và mô hình | Xác định phần tham khảo ý tưởng, phần sao chép và điều kiện của từng bộ trọng số |
| Waymo | Đối chiếu [điều khoản nguồn](https://waymo.com/open/terms/) với người truy cập, môi trường lưu và mục đích sử dụng. Nếu chưa rõ, dùng mẫu tự tạo |

## Xử lý sự cố

Khi nghi chia sẻ nhầm, tạm dừng đường truy cập liên quan, thu hồi thông tin truy cập bị ảnh hưởng, bảo toàn nhật ký và báo người chịu trách nhiệm. Xác định mã dữ liệu, thời gian, đối tượng và phạm vi. Trước khi mở lại, kiểm thử quyền với tài khoản đúng và sai, ghi biện pháp, người xác nhận và ngày kiểm lại. Không đính kèm dữ liệu thật vào báo cáo sự cố công khai.
