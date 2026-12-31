# Kiểm tra API trên bản đang chạy

Các bài này gọi máy chủ thật, tạo tài khoản và dữ liệu giả. Chỉ chạy trên bản thử, không chạy trên bản có dữ liệu của nhóm. Kết quả từng lần chạy nằm ở minh chứng.

| Tệp | Kiểm tra | Việc | Tham số |
|---|---|---|---|
| `tao_doan_mau.py` | Tạo đoạn giả lập 40–43 có xe a17, a18 | K04 | thư mục ra |
| `kiem_tra_luong_goc.py` | Nạp, lưu, đọc lại qua API gốc của Xtreme1 | K04 | thư mục đoạn mẫu, địa chỉ, tên lần chạy |
| `kiem_tra_dang_nhap.py` | TC-01, mật khẩu và phiên | K06 | địa chỉ, tên dự án Compose |
| `kiem_tra_tai_khoan.py` | Đăng ký, đăng xuất, xóa tài khoản, kho tệp | K06 | địa chỉ, `mo` hoặc `dong`, tệp trạng thái |
| `kiem_tra_du_an.py` | Dự án, vai, giao việc, quyền đọc tệp, chặn đường ghi gốc | K07 | địa chỉ, container MySQL, thư mục đoạn mẫu, tệp trạng thái |
| `kiem_tra_khoa.py` | Khóa sửa theo nhiệm vụ | K08 | địa chỉ, container MySQL, tệp trạng thái |
| `kiem_tra_luu_nhan.py` | Đọc, lưu nhãn, mặt nạ, TC-18A, TC-18B, TC-19 | K10 | địa chỉ, container MySQL, tệp trạng thái |
| `kiem_tra_hinh_anh.py` | Đa giác có lỗ, đường, điểm, elip, hộp khối trên ảnh, thẻ khung, hộp xoay, gộp và tách vật, xuất và nhập | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_noi_suy.py` | Tự tính hộp 2D và 3D giữa hai mốc, đặt và bỏ mốc, đổi chế độ, thiếu tư thế xe | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_mot_khung.py` | Hình một khung và chuyển sang theo dõi | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_thuoc_tinh.py` | Thuộc tính của lớp, thứ tự trước sau, nhóm, xuất và nhập | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_the_khung.py` | Tag của khung: danh sách và thuộc tính riêng, lưu nhãn, nghiệm thu, xuất và nhập | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_duyet.py` | Duyệt hai vòng, góp ý, nghiệm thu, mở lại, TC-02, TC-04 đến TC-07 | K13, K14 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_ke_hoach.py` | Hạn làm, ưu tiên, ghi chú, tiến độ, hủy và khôi phục nhiệm vụ | Sau K18 | địa chỉ, container MySQL, tệp trạng thái |
| `kiem_tra_mo_duong.py` | Lớp và mã số lớp, mỗi đoạn một việc bản đồ, nguồn AI, thời gian thao tác, tệp điểm tạm, gói có hai loại việc mới | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu |
| `kiem_tra_goi.py` | Xuất gói và nhập sang dự án trống | K16 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu, tệp zip ra nếu cần giữ |
| `kiem_tra_waymo.py` | Nạp một đoạn Waymo thật, lưu và đọc lại hộp 3D gốc | K17 | địa chỉ, container MySQL, tệp trạng thái, thư mục do [waymo_sang_xtreme1.py](../../tools/waymo_sang_xtreme1.py) tạo |
| `kiem_tra_tai.py` | Nhiều phiên cùng lưu trong 30 phút, đo thời gian lưu | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, số phút, số phiên |
| `chuan_bi_nhom.py` | Tạo tài khoản và nhiệm vụ cho buổi kiểm tra của nhóm | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục đoạn mẫu, địa chỉ thành viên mở, tệp ra |
| `kiem_tra_mo_hinh.py` | Mô hình ảnh trên CPU và dịch vụ LiDAR giả qua luồng của Xtreme1 | Sau K18 | địa chỉ, container MySQL, tệp trạng thái, thư mục dữ liệu, container [model-thu](../../vam/model-thu/README.md) |

`kiem_tra_du_an.py` cần tài khoản Lead qua hai biến `VAM_LEAD_USER` và `VAM_LEAD_PASSWORD`. Tệp trạng thái giữ mật khẩu này cho các bài sau, nên chỉ dùng tài khoản Lead thử. `kiem_tra_luong_goc.py`, `kiem_tra_dang_nhap.py` và `kiem_tra_tai_khoan.py mo` cần máy chủ bật `VAM_REGISTER_ENABLED=true`.

`chung.py` giữ phần dùng chung của các bài từ `kiem_tra_khoa.py` trở xuống. Chạy `kiem_tra_du_an.py` trước, vì nó tạo dự án và tệp trạng thái cho các bài đó. Bài khóa và bài lưu nhãn dùng chung nhiệm vụ nên chạy lần lượt. Hai bài này xóa khóa của ba việc mẫu 2D, mặt nạ và 3D, nên không mở ba việc đó bằng tay và không chạy bài khác cùng lúc. Các bài còn lại chỉ nhả khóa của chính mình. Bài duyệt và bài gói tự tạo nhiệm vụ nên chạy song song được. Tệp trạng thái chứa mật khẩu thử, để ngoài repo.

```powershell
python -B code/tests/api/kiem_tra_khoa.py http://127.0.0.1:8190 vamdev-mysql-1 C:/duong-dan-ngoai-repo/state.json
```

`tao_doan_mau.py` cần numpy và Pillow, `kiem_tra_luu_nhan.py`, `kiem_tra_goi.py`, `kiem_tra_thuoc_tinh.py` cần Pillow, `kiem_tra_waymo.py` cần numpy, công cụ chuyển Waymo cần numpy và pyarrow. Các bài còn lại chỉ dùng thư viện chuẩn của Python. Bài nào có tham số container hoặc tên dự án Compose thì gọi lệnh `docker` trên máy chạy bài. `kiem_tra_mo_hinh.py` dừng rồi bật lại container mô hình, chỉ chạy trên bản thử của riêng mình.
