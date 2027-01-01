# 17 · Dựng môi trường phát triển

[Mục lục](../README.md)

Sau bốn bước, bạn chạy được VAM trên máy mình và mở được một việc ảnh, một việc LiDAR mẫu. Cần Git và Docker Desktop, ổ chứa Docker còn trống khoảng 25 GB. Bước 4 cần thêm Python 3.9 trở lên. Các lệnh viết cho PowerShell. Lệnh `docker compose` chạy trong `code/vam`, lệnh Python chạy từ gốc repo.

## 1. Lấy mã

```powershell
git clone https://github.com/Pennywise111124/VAM-Tool.git
Set-Location -LiteralPath ./VAM-Tool/code/vam
```

Cấu trúc mã xem [code/README.md](../../code/README.md). Báo cáo và minh chứng nằm ở repo báo cáo riêng của nhóm.

## 2. Bật VAM

```powershell
docker compose up -d
```

Lần đầu Docker tải các image đã build sẵn nên lâu, các lần sau bật trong khoảng một phút. Lệnh chạy xong thì mở `http://127.0.0.1:8190`. Tắt bằng `docker compose stop`, dữ liệu vẫn còn.

- **Không phải đặt mật khẩu** khi chạy trên máy mình, vì chỉ máy này mở được các cổng của VAM.
- **Mở cho máy khác** thì phải có `.env` đủ các dòng theo `.env.example`, nếu thiếu Compose sẽ không chạy. Làm theo [mục 19](../08_DevOps/19_Van_hanh.md). Đã có `.env` từ trước thì giữ nguyên, vì dữ liệu đã tạo dùng mật khẩu trong đó. Không gửi tệp này cho ai.
- **Không tải được image** của VAM thì Docker tự build từ mã trên máy.
- **Trùng cổng 8190** thì ghi `VAM_PORT=8390` vào `.env`. Cổng khác thì đổi trong `docker-compose.override.yml`. Docker Compose tự đọc hai tệp này và Git bỏ qua chúng.

Dữ liệu đi theo tên dự án Compose `vam`, không theo thư mục. Clone ra thư mục khác vẫn thấy dữ liệu cũ. Muốn một bản có dữ liệu riêng thì thêm `-p vam2` vào mọi lệnh `docker compose`, tắt bản cũ hoặc đổi cổng, và thay `vam-mysql-1` bằng `vam2-mysql-1` ở bước 4. Hai bản vẫn dùng chung tên image, nên build ở bản này sẽ thay image của bản kia.

## 3. Tạo tài khoản Lead

Trên trang web, bấm **Sign up** và đăng ký bằng email `lead@vam.local`, mật khẩu tự đặt. Vào trang **Projects** thấy nút tạo dự án là đúng. Muốn dùng email khác thì đặt `VAM_LEADS` trong `.env` rồi chạy lại `docker compose up -d`.

Các tài khoản khác do Lead cấp ở trang **Accounts**.

## 4. Tạo việc để mở thử

Các bài này tạo dữ liệu giả lập, không cần tải Waymo. Lệnh đầu đưa bạn từ `code/vam` về gốc repo. Thư mục `C:/vam-thu` nằm ngoài repo vì chứa mật khẩu thử. Đã đổi cổng hoặc email ở trên thì sửa theo trong các lệnh.

```powershell
Set-Location -LiteralPath ../..
python -m pip install numpy pillow
New-Item -ItemType Directory -Force C:/vam-thu/doan-mau
python -B code/tests/api/tao_doan_mau.py C:/vam-thu/doan-mau
$env:VAM_LEAD_USER = 'lead@vam.local'
$env:VAM_LEAD_PASSWORD = 'mật khẩu bạn đặt ở bước 3'
python -B code/tests/api/kiem_tra_du_an.py http://127.0.0.1:8190 vam-mysql-1 C:/vam-thu/doan-mau C:/vam-thu/state.json
python -B code/tests/api/chuan_bi_nhom.py http://127.0.0.1:8190 vam-mysql-1 C:/vam-thu/state.json C:/vam-thu/doan-mau http://127.0.0.1:8190 C:/vam-thu/tai-khoan.md
```

Mở `C:/vam-thu/tai-khoan.md`. Tệp này có tài khoản người gán, người duyệt, quản lý và đường mở từng việc. Dùng `gan1` cho việc ảnh và `gan2` cho việc LiDAR, một tài khoản mở ở cửa sổ thường, tài khoản kia ở cửa sổ ẩn danh, vì hai cửa sổ thường dùng chung đăng nhập. **Dựng xong khi** cả hai việc đều vẽ được một hộp, lưu, tải lại trang và thấy đúng hộp đó.

## Khi sửa mã

Tạo nhánh theo [AGENTS.md](../../AGENTS.md) trước khi sửa. Sau khi sửa, build lại đúng phần đã đổi, chạy trong `code/vam`:

```powershell
docker compose build frontend
docker compose up -d frontend
docker compose restart nginx
```

Sửa Java thì thay `frontend` bằng `backend`. Phải khởi động lại `nginx` thì trang mới tìm đúng container vừa tạo. Mỗi trình vẽ build ở một tầng riêng nên sửa một trình vẽ không phải build lại các trình khác. Image build trên máy thay cho image đã tải, và không tự đổi khi bạn chuyển nhánh. Đổi nhánh thì build lại. Đang thử mã của mình thì không chạy `docker compose pull`, vì bản tải về sẽ thay bản vừa build.

Muốn quay về bản mới nhất của `main`:

```powershell
git switch main
git pull
docker compose pull backend frontend
docker compose up -d
docker compose restart nginx
```

GitHub build lại image sau mỗi PR gộp có sửa frontend hoặc backend. Xem đã xong chưa ở tab [Actions](https://github.com/Pennywise111124/VAM-Tool/actions).

| Thành phần | Phiên bản trong mã |
|---|---|
| Backend | Java 11, Spring Boot 2.6.6, MyBatis-Plus, Flyway 7.15.0 |
| Frontend | Vue 3, TypeScript, Node 16 |
| Dịch vụ | Nginx 1.22, MySQL 5.7, Redis 6.2, MinIO |

Mô hình AI cần GPU NVIDIA được bật riêng bằng `--profile model`. Máy không có GPU thì dùng [model-thu](../../code/vam/model-thu/README.md) để thử luồng.

## Khi không chạy

| Dấu hiệu | Cách xử lý |
|---|---|
| Compose báo `Set it in .env` | Đã đặt `VAM_BIND` để mở cho máy khác nhưng `.env` chưa đủ. Chép `.env.example` thành `.env` rồi điền hết các dòng |
| Tải image báo `denied` hoặc `unauthorized` | Docker đang giữ đăng nhập GitHub cũ. Chạy `docker logout ghcr.io` rồi thử lại |
| `port is already allocated` | Cổng 8190–8295 đang có chương trình khác dùng. Tắt chương trình đó, hoặc đổi cổng theo bước 2 |
| `backend` không lên `healthy` | Xem `docker compose logs backend`. Hay gặp khi đổi mật khẩu sau lần chạy đầu, hoặc khi cơ sở dữ liệu đã chạy tệp migration của một nhánh chưa gộp |
| Flyway báo lệch phiên bản | Quay lại nhánh đã tạo cơ sở dữ liệu đó rồi build lại `backend`. Bản thử chỉ có dữ liệu giả lập thì có thể tạo lại từ đầu bằng `docker compose down -v`. Lệnh này xóa hết dữ liệu VAM trên máy, không dùng trên máy chung |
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
