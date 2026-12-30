# 17 · Dựng môi trường phát triển

[Tất cả vai trò](../README.md) · [Thư mục này](README.md) · Triển khai VAM trên Xtreme1 v0.9.3 · Đợt 1

## 1. Phân biệt mã nguồn và bản chạy thử

Mã nguồn nằm tại [code/vam](../../code/vam/README.md), phát triển từ [Xtreme1 v0.9.3](https://github.com/xtreme1-io/xtreme1/tree/v0.9.3). Bản giải nén của Xtreme1 chỉ có `docker-compose.yml` và `deploy/` chạy image dựng sẵn, thiếu hai thư mục để sửa mã. Không ghép thay đổi vào container đang chạy. Không dùng chung volume với máy đang chứa dữ liệu thật.

## 2. Lấy mã từ repo chung

Repo [VAM-Tool](https://github.com/Pennywise111124/VAM-Tool) là `origin` cho cả mã và tài liệu. Báo cáo và minh chứng của nhóm nằm ở repo báo cáo riêng.

```powershell
git clone https://github.com/Pennywise111124/VAM-Tool.git
Set-Location -LiteralPath ./VAM-Tool
git remote -v
Test-Path -LiteralPath ./code/vam/backend/pom.xml
```

Lệnh cuối phải trả `True`.

**So với nguồn gốc.** Repo này bắt đầu từ một commit, không mang lịch sử Xtreme1. Khi cần xem nhóm đã sửa gì hoặc lấy bản vá, thêm `upstream` rồi so hai cây mã. Tag phải đúng commit `0871939f400fd9226d2e28a752b4ba79fc677fb6`.

```powershell
git remote add upstream https://github.com/xtreme1-io/xtreme1.git
git fetch --no-tags upstream tag v0.9.3
git rev-list -n 1 v0.9.3
git diff --stat "v0.9.3^{tree}" HEAD:code/vam
```

Trước khi ghép một bản vá, kiểm tra giấy phép và các tệp cấu hình mẫu. Không sao chép dữ liệu, secret hoặc thư mục .git của dự án khác vào code.

**Bắt đầu một việc.** Thành viên chạy `git fetch origin`, tạo nhánh việc từ `origin/main` theo [mục 18](18_Quy_uoc.md) và mở PR vào `main`. Từ đây các đường dẫn `frontend/` và `backend/` tính từ gốc mã Xtreme1. Lệnh kiểm tra tài liệu luôn chạy tại gốc repo chung.

```powershell
Set-Location -LiteralPath ./code/vam
Test-Path -LiteralPath ./frontend/pc-tool/src/api/common.ts
Test-Path -LiteralPath ./backend/pom.xml
docker compose version
```

| Thành phần | Phiên bản theo mã nguồn | Cách kiểm tra |
|---|---|---|
| Backend | Java 11, Spring Boot 2.6.6, Maven, MyBatis-Plus, Flyway 7.15.0 | [pom.xml](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/pom.xml). Nếu dùng JDK và Maven cục bộ, chạy `mvn -f backend/pom.xml test` trên cấu hình thử |
| Frontend | Vue 3, TypeScript, Node 16 trong image build | [Dockerfile](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/frontend/Dockerfile) build lần lượt main, image-tool, pc-tool và text-tool. Kiểm tra từng package nếu build dừng |
| Hạ tầng | Nginx, MySQL 5.7, Redis 6.2, MinIO, pcd-tools | [Compose của tag](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/docker-compose.yml). Kiểm kê image và dịch vụ mô hình thực chạy |

## 3. Build hai thành phần từ mã đã sửa

Tại thư mục gốc Xtreme1, tạo bản cấu hình phát triển riêng. Không ghi đè nếu đã có.

```powershell
if (-not (Test-Path -LiteralPath ./docker-compose.develop.yml)) {
    Copy-Item -LiteralPath ./docker-compose.yml -Destination ./docker-compose.develop.yml
}
```

Bản VAM đã cấu hình `build` cho backend và frontend với tên image `vam-backend:dev` và `vam-frontend:dev`. Nếu tệp phát triển cũ còn dùng image dựng sẵn, đối chiếu lại từng dịch vụ với `docker-compose.yml` của nhánh này. Giữ cấu hình riêng của máy.

**Trước khi khởi động**, chép `.env.example` thành `.env` và điền mật khẩu MySQL, MinIO cùng khóa JWT, mỗi giá trị một chuỗi ngẫu nhiên. Compose dừng ngay nếu thiếu. Với volume đã có dữ liệu, dùng lại đúng mật khẩu đang chạy. Gỡ ánh xạ cổng ra máy chủ của dịch vụ nội bộ. Trên máy phát triển chỉ công bố Nginx ở `127.0.0.1:8190:80` hoặc cổng trống khác. `docker-compose.yml` mặc định như vậy. Muốn mở cho mạng nội bộ thì đặt `VAM_BIND` bằng IP nội bộ của máy chủ. Đăng ký tự do mặc định đã tắt, xem cách tạo tài khoản Lead đầu tiên ở dưới. Đổi tên dự án Compose chưa đủ để tránh trùng cổng. Kiểm tra đường dẫn volume, chỉ dùng cơ sở dữ liệu thử. Nếu có dịch vụ tùy chọn cần GPU, xác nhận cấu hình CPU/GPU và phụ thuộc trước khi bật.

```powershell
docker compose -p vamdev -f docker-compose.develop.yml config --quiet
docker compose -p vamdev -f docker-compose.develop.yml config --services
docker compose -p vamdev -f docker-compose.develop.yml build backend frontend
docker compose -p vamdev -f docker-compose.develop.yml up -d
docker compose -p vamdev -f docker-compose.develop.yml ps
docker compose -p vamdev -f docker-compose.develop.yml images
```

**Tạo tài khoản Lead đầu tiên.** Làm khi Nginx còn chỉ nghe ở `127.0.0.1`, vì lúc này ai mở được trang cũng đăng ký được.

1. Trong tệp `.env` cạnh tệp compose, đặt hai dòng `VAM_LEADS=<email của Lead>` và `VAM_REGISTER_ENABLED=true`. Nhiều Lead thì cách nhau bằng dấu phẩy. Git bỏ qua tệp này. Chạy lại `up -d backend`.
2. Đăng ký trên trang web bằng đúng email đó.
3. Đổi thành `VAM_REGISTER_ENABLED=false`, chạy lại `up -d backend`. Chỉ mở cho mạng nội bộ sau bước này.

Từ đó Lead vào **Việc của tôi → Tạo dự án hoặc tài khoản** hoặc dùng [API](../02_Backend/08_API.md). Chưa ghi `VAM_LEADS` thì không ai tạo được dự án.

**Thành viên phát triển chức năng** chạy bản riêng trên máy mình, ghi email của chính mình vào `VAM_LEADS` ở bản đó và làm đủ ba bước trên. Dữ liệu thử tạo bằng `tao_doan_mau.py` và `kiem_tra_du_an.py` trong [code/tests/api](../../code/tests/api/README.md). Trên máy dùng chung, Lead tạo cho mỗi thành viên một dự án thử rồi giao vai quản lý. Người đó tự nạp dataset, thêm người và chia việc trong dự án của mình.

Kiểm tra từng bước thành công trước khi chạy bước sau. Khi đổi mã, build lại thành phần đã sửa và chạy lại `up -d`. Không gửi nội dung cấu hình chứa khóa vào log chung. Cách đưa bản build lên máy nhóm ở [19 · Vận hành](../08_DevOps/19_Van_hanh.md).

## 4. Đổi tên sản phẩm thành VAM

Phần đổi tên đã làm xong trước khi tách repo. Các bước dưới dùng khi thêm phần mới hoặc lấy bản vá từ nguồn. Khi so với bản gốc, chạy hai bản trong hai môi trường độc lập.

1. Từ `code/vam/`, dùng `git grep -in -I xtreme1 -- .` để kiểm kê chuỗi trong mã và cấu hình. Rà thêm ảnh, biểu tượng, favicon và logo. Phân loại trước khi sửa từng nhóm.
2. Đặt tên hiển thị **VAM** trên trang đăng nhập, tiêu đề tab, thanh điều hướng, trang quản lý, các trình vẽ, thông báo, bản dịch và hướng dẫn chạy. Dùng biểu trưng của nhóm hoặc chữ VAM nếu chưa có logo. Kiểm tra cả khi tải lại trang và mở trực tiếp trình vẽ.
3. Dùng `vam` cho tên kỹ thuật mới, ví dụ `vam-backend`, `vam-frontend` và dự án Compose phát triển `vamdev`. Khi đổi định danh có tham chiếu chéo, cập nhật đồng thời cấu hình build, tuyến proxy, kết nối dịch vụ và kiểm thử. Với DB, bucket và volume đã có dữ liệu, cần phương án di chuyển và phục hồi trước khi đổi tên. Không thay chuỗi hàng loạt trong mã hoặc dữ liệu.
4. Giữ nguồn upstream, lịch sử, giấy phép, thông báo bản quyền và tài liệu nghiên cứu gốc. Ghi lại các định danh còn phải giữ để tương thích và lý do. Tên tài nguyên bên ngoài phải trỏ đúng tới nguồn đang dùng.
5. Build lại, kiểm tra đăng nhập, hiển thị ảnh và LiDAR, lưu rồi mở lại trên bản sao dữ liệu thử. So với K04 và lưu ảnh trước, sau cùng mã commit đổi tên. Nếu gặp lỗi, quay lại bản đối chứng và kiểm tra từng nhóm thay đổi.

## 5. Kiểm tra và bàn giao

1. Mở `http://127.0.0.1:8190/` nếu giữ cổng trên. Đăng nhập bằng tài khoản thử. Kiểm tra dataset, danh mục lớp, ảnh và một cảnh LiDAR. Ghi phiên bản gốc đang chạy trước khi áp dụng thay đổi.
2. Với nhánh đã có VAM, tạo hai xe cùng khung. Sửa a17, xác nhận a18 không thay đổi. Thử người duyệt chỉ xem rồi kiểm tra trạng thái sau khởi động lại. Ghi rõ bước chưa chạy được nếu nhánh chưa có chức năng.
3. Trên một DB thử mới, kiểm tra MySQL đã tạo bảng nền trước khi Flyway xử lý migration VAM. Với DB nâng cấp dùng bản sao có dữ liệu. Đối chiếu [quy tắc migration](../02_Backend/07_Co_so_du_lieu.md). Không xóa volume để xử lý lỗi khởi động.
4. Từ gốc repo, chạy [kiểm tra tài liệu](../../code/README.md). Đối chiếu kết quả build và giới hạn trước khi đánh dấu hoàn thành.
