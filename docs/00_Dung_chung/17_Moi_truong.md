# 17 · Dựng môi trường phát triển

[Mục lục](../README.md)

Sau năm bước, bạn chạy được VAM trên máy mình và mở được một việc ảnh, một việc LiDAR mẫu. Cần Git, Docker Desktop và Python 3.9 trở lên. Các lệnh viết cho PowerShell. Lệnh `docker compose` chạy trong `code/vam`, lệnh Python chạy từ gốc repo.

Chỉ dùng thử, không sửa mã, thì xin Lead gói Docker chạy sẵn và làm theo tệp `HUONG_DAN.md` trong gói. Gói đó chạy dưới tên `vam` và cũng dùng cổng 8190, nên tắt nó trước khi chạy bản build từ mã.

## 1. Lấy mã

```powershell
git clone https://github.com/Pennywise111124/VAM-Tool.git
Set-Location -LiteralPath ./VAM-Tool
```

Mã ứng dụng nằm trong `code/vam/`, xem [cấu trúc mã](../../code/README.md). Báo cáo và minh chứng nằm ở repo báo cáo riêng của nhóm.

## 2. Đặt mật khẩu

Đã có tệp `.env` thì giữ nguyên, bỏ qua lệnh chép dưới đây.

```powershell
Copy-Item -LiteralPath ./code/vam/.env.example -Destination ./code/vam/.env
```

Mở `code/vam/.env` và điền:

| Dòng | Giá trị |
|---|---|
| `VAM_MYSQL_ROOT_PASSWORD`, `VAM_MYSQL_PASSWORD`, `VAM_MINIO_PASSWORD`, `VAM_JWT_SECRET` | Mỗi dòng một chuỗi ngẫu nhiên khác nhau, lấy bằng `python -c "import secrets; print(secrets.token_hex(32))"` |
| `VAM_LEADS` | Email của chính bạn trên bản chạy ở máy mình |
| `VAM_REGISTER_ENABLED` | `true` cho tới hết bước 4 |

Git bỏ qua tệp `.env`. Không gửi tệp này cho ai. Đã chạy một lần thì giữ nguyên bốn mật khẩu, vì dữ liệu đã tạo dùng mật khẩu đó.

## 3. Build và chạy

```powershell
Set-Location -LiteralPath ./code/vam
docker compose -p vamdev config --quiet
docker compose -p vamdev build backend frontend
docker compose -p vamdev up -d
docker compose -p vamdev ps
Set-Location -LiteralPath ../..
```

Lệnh `config --quiet` không in gì là cấu hình đủ. Nếu `.env` thiếu mật khẩu, lệnh báo tên dòng còn thiếu. Hai image được build là `vam-backend:dev` và `vam-frontend:dev`.

Lần đầu Docker phải tải và build nên lâu, các lần sau nhanh hơn. Khi `backend` và `mysql` báo `healthy` thì mở `http://127.0.0.1:8190`. Mặc định chỉ máy này mở được.

Tham số `-p` đặt tên dự án Compose, và mỗi tên có vùng dữ liệu riêng. Chạy lại `vamdev` từ một thư mục khác vẫn dùng dữ liệu `vamdev` cũ. Muốn có bản tách riêng thì đặt tên khác, ví dụ `vamdev2`, dừng bản cũ hoặc đổi các cổng 8190–8295 bị trùng, rồi thay tên đó trong mọi lệnh bên dưới, kể cả `vamdev-mysql-1`. Cấu hình riêng của máy đặt trong `code/vam/docker-compose.override.yml`. Docker Compose tự đọc tệp này và Git bỏ qua nó.

## 4. Tạo tài khoản Lead

1. Trên trang web, đăng ký bằng đúng email đã ghi ở `VAM_LEADS`.
2. Đổi `.env` thành `VAM_REGISTER_ENABLED=false`, rồi trong `code/vam` chạy `docker compose -p vamdev up -d backend`. Đợi `backend` báo `healthy` thì chạy `docker compose -p vamdev restart nginx`.
3. Đăng nhập lại và mở trang **Projects**. Có nút tạo dự án là đúng.

Từ đây mọi tài khoản khác do Lead cấp ở trang **Accounts**.

## 5. Tạo việc để mở thử

Các bài này tạo dữ liệu giả lập, không cần tải Waymo. Chạy từ gốc repo. Thư mục `C:/vam-thu` nằm ngoài repo vì chứa mật khẩu thử.

```powershell
python -m pip install numpy pillow
New-Item -ItemType Directory -Force C:/vam-thu/doan-mau
python -B code/tests/api/tao_doan_mau.py C:/vam-thu/doan-mau
$env:VAM_LEAD_USER = 'email của bạn'
$env:VAM_LEAD_PASSWORD = 'mật khẩu của bạn trên bản thử'
python -B code/tests/api/kiem_tra_du_an.py http://127.0.0.1:8190 vamdev-mysql-1 C:/vam-thu/doan-mau C:/vam-thu/state.json
python -B code/tests/api/chuan_bi_nhom.py http://127.0.0.1:8190 vamdev-mysql-1 C:/vam-thu/state.json C:/vam-thu/doan-mau http://127.0.0.1:8190 C:/vam-thu/tai-khoan.md
```

Mở `C:/vam-thu/tai-khoan.md`. Tệp này có tài khoản người gán, người duyệt, quản lý và đường mở từng việc. Dùng `gan1` cho việc ảnh và `gan2` cho việc LiDAR, mỗi tài khoản một cửa sổ trình duyệt riêng. **Dựng xong khi** cả hai việc đều vẽ được một hộp, lưu, tải lại trang và thấy đúng hộp đó.

## Khi sửa mã

Tạo nhánh theo [AGENTS.md](../../AGENTS.md) trước khi sửa. Sau khi sửa, build lại đúng phần đã đổi, chạy trong `code/vam`:

```powershell
docker compose -p vamdev build frontend
docker compose -p vamdev up -d frontend
docker compose -p vamdev restart nginx
```

Sửa Java thì thay `frontend` bằng `backend`. Phải khởi động lại `nginx` thì trang mới tìm đúng container vừa tạo. Mỗi trình vẽ build ở một tầng riêng nên sửa một trình vẽ không phải build lại các trình khác.

| Thành phần | Phiên bản trong mã |
|---|---|
| Backend | Java 11, Spring Boot 2.6.6, MyBatis-Plus, Flyway 7.15.0 |
| Frontend | Vue 3, TypeScript, Node 16 |
| Dịch vụ | Nginx 1.22, MySQL 5.7, Redis 6.2, MinIO |

Mô hình AI cần GPU NVIDIA được bật riêng bằng `--profile model`. Máy không có GPU thì dùng [model-thu](../../code/vam/model-thu/README.md) để thử luồng.

## Khi không chạy

| Dấu hiệu | Cách xử lý |
|---|---|
| Compose báo `Set it in .env` | Còn dòng mật khẩu trống ở bước 2 |
| `port is already allocated` | Cổng 8190–8295 đang có chương trình khác dùng, xem lại bước 3 |
| `backend` không lên `healthy` | Xem `docker compose -p vamdev logs backend`. Hay gặp khi đổi mật khẩu sau lần chạy đầu, hoặc khi cơ sở dữ liệu đã chạy tệp migration của một nhánh chưa gộp |
| Flyway báo lệch phiên bản | Quay lại nhánh đã tạo cơ sở dữ liệu đó. Bản thử chỉ có dữ liệu giả lập thì có thể tạo lại từ đầu bằng `docker compose -p vamdev down -v`. Lệnh này xóa hết dữ liệu của bản `vamdev`, không dùng trên máy chung |
| Trang nạp dữ liệu nhưng không thấy việc | Đăng nhập đúng tài khoản được giao trong `tai-khoan.md` |

Vướng quá 30 phút thì gửi lỗi vào nhóm, không gửi kèm `.env`. Đưa bản build lên máy chung theo [mục 19](../08_DevOps/19_Van_hanh.md).

## So với mã Xtreme1 gốc

Repo bắt đầu từ một commit, không mang lịch sử Xtreme1. Khi cần xem nhóm đã sửa gì hoặc lấy bản vá, thêm `upstream` rồi so hai cây mã. Tag phải đúng commit `0871939f400fd9226d2e28a752b4ba79fc677fb6`.

```powershell
git remote add upstream https://github.com/xtreme1-io/xtreme1.git
git fetch --no-tags upstream tag v0.9.3
git rev-list -n 1 v0.9.3
git diff --stat "v0.9.3^{tree}" HEAD:code/vam
```

Các tên phải giữ nguyên từ Xtreme1 ghi ở [code/README.md](../../code/README.md#ten-giu-nguyen).
