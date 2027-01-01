# Góp ý khi dùng thử VAM

[Mục lục](README.md)

Gặp lỗi hoặc muốn VAM có thêm gì thì gửi vào [Issues của repo](https://github.com/Pennywise111124/VAM-Tool/issues). Mỗi góp ý là một mục riêng, có số, người nhận và trạng thái.

## Gửi một góp ý

Cần có tài khoản GitHub và đã đăng nhập.

1. Tìm vài từ khóa trong [danh sách góp ý](https://github.com/Pennywise111124/VAM-Tool/issues?q=is%3Aissue), ví dụ `Ctrl+S`. Đã có mục giống thì bình luận thêm vào mục đó.
2. Chưa có thì mở [trang chọn mẫu](https://github.com/Pennywise111124/VAM-Tool/issues/new/choose).
3. Chọn **Báo lỗi** khi VAM chạy sai, chọn **Đề xuất** khi muốn thêm hoặc đổi cách dùng.
4. Viết tiếp tiêu đề sau chữ có sẵn, ví dụ `[Lỗi] Mất hộp khi chuyển khung ngay sau Ctrl+S`.
5. Điền các ô rồi bấm **Create**. Muốn thêm ảnh thì kéo thả vào ô mô tả.

Mỗi mục chỉ ghi một ý. Ba lỗi thì gửi ba mục, vì mỗi lỗi có thể do một người khác nhau sửa.

## Không đưa lên

Repo này công khai, ai cũng xem được. Xóa hoặc sửa mục sau đó vẫn có thể đã có người xem hoặc lưu lại.

- Mật khẩu, khóa API, email, tài khoản thử, địa chỉ máy chung. Chụp màn hình thì cắt bỏ thanh địa chỉ.
- Ảnh có dữ liệu Waymo, kể cả ảnh chụp trình vẽ. Lỗi chỉ gặp trên dữ liệu Waymo thì ghi mã việc và số khung, không kèm ảnh. Cần ảnh minh họa thì làm lại trên dữ liệu tự tạo.
- Lỗi lộ dữ liệu, xem hoặc sửa được việc không phải của mình. Nhắn riêng Lead.

## Viết sao cho sửa được ngay

| Khó sửa | Dễ sửa |
|---|---|
| Trang 3D bị lỗi | Việc 123, khung 12: bấm F rồi kéo quanh xe, không có hộp nào hiện ra |
| Lưu không được | Bấm Ctrl+S lúc 14:20, trang báo “…”, tải lại thì mất hai hộp vừa vẽ |
| Nên làm giống CVAT | Muốn chọn nhiều hộp rồi đổi lớp một lần. CVAT có ở menu … |

Chọn mức độ theo hậu quả:

| Mức | Khi nào |
|---|---|
| Nghiêm trọng | Mất nhãn, hoặc nhãn bị sai sau khi lưu |
| Lớn | Không làm tiếp được việc chính |
| Vừa | Vẫn làm được bằng cách khác |
| Nhỏ | Chữ, màu, vị trí nút |

Gặp mức Nghiêm trọng thì dừng việc đang làm và nhắn Lead ngay sau khi gửi.

## Sau khi gửi

| Trạng thái | Nghĩa là |
|---|---|
| Open, chưa có Assignees | Chờ Lead xem |
| Open, có Assignees | Đã có người nhận sửa |
| Closed as duplicate | Trùng với mục khác, theo dõi ở mục được dẫn |
| Closed as not planned | Không làm, có ghi lý do |
| Closed as completed | Bản sửa đã gộp vào `main`. Máy chung có bản này sau lần cập nhật kế tiếp |

Người sửa hỏi thêm thì trả lời ngay trong mục đó. Khi có bản mới, người gửi thử lại theo đúng các bước đã ghi. Vẫn còn lỗi thì bấm **Reopen issue**, không thấy nút này thì bình luận để Lead mở lại.

## Lead tổng hợp

1. Gộp mục trùng: đóng mục mới hơn bằng **Close as duplicate** và dẫn về mục cũ.
2. Xếp theo mức độ, rồi theo khu ở [mục 18](00_Dung_chung/18_Quy_uoc.md#khu). Ô **Ở trang nào** cho biết khu, lỗi ở phần khung chung thì Lead nhận.
3. Chốt việc nào làm rồi chọn người ở **Assignees**. Không làm thì ghi lý do và đóng bằng **Close as not planned**.

| Ở trang nào | Khu thường nhận |
|---|---|
| 3D Segmentation | A |
| HD Map | B |
| 2D, 2D Segmentation | C |
| Projects, duyệt, QC | E |
| 3D, hộp | F |
| My tasks, Datasets, đăng nhập, cài đặt, xuất gói | Lead xem rồi chuyển |

Chuyển đổi dữ liệu và hình chiếu 3D lên ảnh thuộc khu D.

## Người sửa

Chỉ bắt đầu khi Lead đã đặt tên mình ở **Assignees**, mỗi mục một người phụ trách. Mục chưa có mã FR thì đặt nhánh là `Issue-12-ten-ngan`, commit bắt đầu bằng `[Issue-12]`. Trong mô tả PR ghi một dòng `Closes #12`, với 12 là số của mục. Khi PR gộp vào `main`, GitHub tự đóng mục đó. PR chỉ sửa một phần thì ghi `Refs #12` để mục vẫn mở.
