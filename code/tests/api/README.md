# Kiểm tra API trên bản đang chạy

Các bài này gọi máy chủ thật, tạo tài khoản và dữ liệu giả. Chỉ chạy trên bản thử, không chạy trên bản có dữ liệu của nhóm. Kết quả từng lần chạy nằm ở minh chứng.

| Tệp | Kiểm tra | Việc | Tham số |
|---|---|---|---|
| `tao_doan_mau.py` | Tạo đoạn giả lập 40–43 có xe a17, a18 | K04 | thư mục ra |
| `kiem_tra_luong_goc.py` | Nạp, lưu, đọc lại qua API gốc của Xtreme1 | K04 | thư mục đoạn mẫu, địa chỉ, tên lần chạy |
| `kiem_tra_dang_nhap.py` | TC-01, mật khẩu và phiên | K06 | địa chỉ, tên dự án Compose |
| `kiem_tra_tai_khoan.py` | Đăng ký, đăng xuất, xóa tài khoản, kho tệp | K06 | địa chỉ, `mo` hoặc `dong`, tệp trạng thái |
| `kiem_tra_du_an.py` | Dự án, vai, giao việc, quyền đọc tệp, chặn đường ghi gốc | K07 | địa chỉ, container MySQL, thư mục đoạn mẫu, tệp trạng thái |
| `kiem_tra_mat_khau.py` | Đổi mật khẩu tạm ở lần đăng nhập đầu, TC-01 | Sau K18 | địa chỉ, container MySQL, tệp trạng thái |
| `kiem_tra_khoa.py` | Khóa sửa theo nhiệm vụ | K08 | địa chỉ, container MySQL, tệp trạng thái |
| `kiem_tra_luu_nhan.py` | Đọc, lưu nhãn, mặt nạ, TC-18A, TC-18B, TC-19 | K10 | địa chỉ, container MySQL, tệp trạng thái |
| `kiem_tra_hinh_anh.py` | Đa giác có lỗ, đường, điểm, elip, hộp khối trên ảnh, thẻ khung, hộp xoay, gộp và tách vật, xuất và nhập | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_noi_suy.py` | Tự tính hộp 2D và 3D giữa hai mốc, đặt và bỏ mốc, đổi chế độ, thiếu tư thế xe | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_mot_khung.py` | Hình một khung và chuyển sang theo dõi | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_thuoc_tinh.py` | Thuộc tính của lớp, thứ tự trước sau, nhóm, xuất và nhập | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_the_khung.py` | Tag của khung: danh sách và thuộc tính riêng, lưu nhãn, nghiệm thu, xuất và nhập | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_duyet.py` | Duyệt hai vòng, góp ý, nghiệm thu, mở lại, TC-02, TC-04 đến TC-07 | K13, K14 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_ke_hoach.py` | Hạn làm, ưu tiên, ghi chú, tiến độ, hủy và khôi phục nhiệm vụ | Sau K18 | địa chỉ, container MySQL, tệp trạng thái |
| `kiem_tra_lay_mau.py` | Lấy mẫu vòng duyệt 2: quyền, bốc đúng 10 trên 20 việc, nghiệm thu sau vòng 1, mở lại, dừng (TC-22) | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_qc.py` | QC lúc nộp: còn cảnh báo thì phải ghi lý do, lý do vào lịch sử, hết cảnh báo thì không đòi | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_mo_duong.py` | Lớp và mã số lớp, mỗi đoạn một việc bản đồ, nguồn AI, thời gian thao tác, tệp điểm tạm, đọc tệp điểm của khung, gói có hai loại việc mới | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_thoi_gian.py` | TC-39, thời gian trung vị theo nguồn: quyền, gửi lại, nhãn chưa đo, mặt nạ tô lại, công đã bỏ, mở lại việc | FR-34 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_datasets.py` | Bấm dữ liệu ở trang Datasets: tự tạo việc, quyền mở, tải thêm, xóa, chuyển dự án, nộp khi chưa có người duyệt | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_noi_track.py` | Nối track giữa hai việc kề nhau: gợi ý, nối, gỡ, quyền, xuất và nhập | H6 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_nhieu_nguoi.py` | Đổi máy giữa chừng, mất mạng rồi người khác lưu xen, trả bài và duyệt lại từ máy khác, bốn phiên cùng lưu | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu, số giây cùng lưu nếu khác 120 |
| `kiem_tra_goi.py` | Xuất gói và nhập sang dự án trống, từ chối gói thiếu khung, lặp khung, trùng mã việc | K16 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu, tệp zip ra nếu cần giữ |
| `kiem_tra_waymo.py` | Nạp một đoạn Waymo thật, lưu và đọc lại hộp 3D gốc | K17 | địa chỉ, container MySQL, tệp trạng thái, thư mục do [waymo_sang_xtreme1.py](../../tools/waymo_sang_xtreme1.py) tạo |
| `kiem_tra_sao_luu.py` | TC-46, sao lưu khi đang có người lưu, khôi phục sang bộ Docker trống, so số lượng và nội dung, kho đích còn tệp cũ, khôi phục lỗi hoặc bị ngắt giữa chừng | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu, địa chỉ máy đích, dự án Compose đích, thư mục ra ngoài repo |
| `kiem_tra_tai.py` | Nhiều phiên cùng lưu trong 30 phút, đo thời gian lưu | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, số phút, số phiên |
| `chuan_bi_nhom.py` | Tạo tài khoản và nhiệm vụ cho buổi kiểm tra của nhóm | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu, địa chỉ thành viên mở, tệp ra |
| `kiem_tra_mo_hinh.py` | Mô hình ảnh trên CPU và dịch vụ LiDAR giả qua luồng của Xtreme1 | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục dữ liệu, container [model-thu](../../vam/model-thu/README.md) |

`kiem_tra_du_an.py` cần tài khoản Lead qua hai biến `VAM_LEAD_USER` và `VAM_LEAD_PASSWORD`. Tệp trạng thái giữ mật khẩu này cho các bài sau, nên chỉ dùng tài khoản Lead thử. `kiem_tra_luong_goc.py`, `kiem_tra_dang_nhap.py` và `kiem_tra_tai_khoan.py mo` cần máy chủ bật `VAM_REGISTER_ENABLED=true`.

`chung.py` giữ phần dùng chung của các bài từ `kiem_tra_khoa.py` trở xuống. Chạy `kiem_tra_du_an.py` trước, vì nó tạo dự án và tệp trạng thái cho các bài đó. Bài khóa và bài lưu nhãn dùng chung nhiệm vụ nên chạy lần lượt. Hai bài này xóa khóa của ba việc mẫu 2D, mặt nạ và 3D, nên không mở ba việc đó bằng tay và không chạy bài khác cùng lúc. Các bài còn lại chỉ nhả khóa của chính mình. Bài duyệt và bài gói tự tạo nhiệm vụ nên chạy song song được. Tệp trạng thái chứa mật khẩu thử, để ngoài repo.

- **Tệp trạng thái của `kiem_tra_tai_khoan.py`** là tệp riêng cho hai lượt `mo` và `dong`. Không dùng chung với `state.json` của các bài khác, vì bài này ghi đè cả tệp.
- **`kiem_tra_sao_luu.py`** cần hai bản thử riêng đang chạy cùng image, ví dụ dự án Compose `tc46src` và `tc46dst`, ở hai địa chỉ khác nhau. Bài từ chối tên `vam`, `vamdev`, `vamthu`. Chạy trước bài dự án, lưu nhãn và duyệt trên bản nguồn. Bản đích phải trống và sẽ bị ghi đè.
- **`kiem_tra_mo_hinh.py`** đọc trong thư mục dữ liệu: `anh.zip` là ảnh có xe được phép dùng, `lidar.zip` là bản đổi tên của `seg-s01-fusion.zip` do `tao_doan_mau.py` tạo, và `dap-an.json` nếu muốn so với đáp án.

```powershell
python -B code/tests/api/kiem_tra_khoa.py http://127.0.0.1:8190 vam-mysql-1 C:/duong-dan-ngoai-repo/state.json
```

`tao_doan_mau.py` cần numpy và Pillow, `kiem_tra_luu_nhan.py`, `kiem_tra_goi.py`, `kiem_tra_thuoc_tinh.py`, `kiem_tra_mo_duong.py` cần Pillow, `kiem_tra_waymo.py` cần numpy, công cụ chuyển Waymo cần numpy và pyarrow. Các bài còn lại chỉ dùng thư viện chuẩn của Python. Bài nào có tham số container hoặc tên dự án Compose thì gọi lệnh `docker` trên máy chạy bài. `kiem_tra_mo_hinh.py` dừng rồi bật lại container mô hình, chỉ chạy trên bản thử của riêng mình.
