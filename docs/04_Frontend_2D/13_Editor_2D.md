# 13 · Gán nhãn trên ảnh 2D

[Mục lục](../README.md)

**Phần việc Frontend 2D.** Đầu vào gồm ảnh gốc, kích thước, camera, khung, danh mục lớp và nhãn. Đầu ra là hình học theo ảnh gốc ở [09 · Dữ liệu Waymo và gói nhãn VAM](../03_Data/09_Du_lieu.md) cùng mã vật ổn định. Bắt đầu từ `VamSession.ts`, `VamMasks.ts` và `VamMask.vue` trong `frontend/image-tool/src/businessNew/vam`. Mặt nạ nhị phân đã có. Ghi nhãn qua [đường lưu VAM](../02_Backend/06_Tich_hop_Xtreme1.md).

## Hộp xe a17

1. Mở task 12, camera FRONT, frame 42. Chọn lớp xe, nhấn B và kéo hai góc. Chuẩn hóa min và max dù kéo ngược. Trên giao diện, tọa độ xyxy là biên trái, trên, phải, dưới. Hộp [100,80,180,140] rộng 80 và cao 60 pixel. Khi lưu, đổi thành x=100, y=80, w=80, h=60 trong khung chính, kèm occluded và outside.
2. Từ tọa độ chuột theo CSS trừ gốc vùng ảnh và độ dịch rồi chia tỷ lệ phóng. Ví dụ gốc hiển thị (20,10), hệ số 2, chuột (220,170) cho (100,80). Không nhân thêm mật độ điểm ảnh nếu thư viện đã đổi.
3. Kéo cạnh để đổi kích thước hoặc kéo tâm để dịch. Giới hạn theo ảnh, từ chối diện tích bằng 0. Khung mới cùng xe giữ mã xe-17. Đổi camera yêu cầu kiểm tra vật tương ứng trước ghép.
4. Gửi theo [08 · Hợp đồng API](../02_Backend/08_API.md). Đổi kích thước cửa sổ, tải lại và so từng cạnh ở hệ ảnh gốc. TC-13 yêu cầu lệch dưới 0,5 px.

## Phân đoạn ảnh

| Công cụ | Quy tắc | Trường hợp thử |
|---|---|---|
| Đa giác | Ít nhất 3 đỉnh phân biệt. Bấm lại điểm đầu, bấm đúp hoặc Enter để khép, báo cạnh tự cắt. Ở trang mặt nạ, còn điểm vẽ dở thì chưa đổi công cụ, chọn, tạo, xóa mặt nạ hay làm lại được | Di chuyển một đỉnh rồi hoàn tác, đỉnh khác không đổi |
| Cọ và tẩy | Cọ tròn hoặc vuông, vòng cỡ cọ đi theo chuột. Vẽ lên mặt nạ độ phân giải gốc, giữ lỗ và nhiều vùng rời của cùng cá thể. Có thể chọn cho nét mới thay phần chồng lên mặt nạ khác, trừ mặt nạ bị khóa | Tô hình vuông 10×10, tẩy vùng trong 2×2. Còn 96 pixel khi dùng mẫu nhị phân thẳng hàng |
| Gợi ý, chưa có | Hiện lớp nháp riêng. Nhận thì tạo thay đổi, Esc hủy | Tắt AI vẫn dùng đa giác, cọ và tẩy |
| Xóa | Track xóa ở mọi khung, Shape và mặt nạ xóa ở khung đang mở. Luôn hỏi trước, báo số khung | Hoàn tác một bước thì hình về đủ mọi khung |

Mặt nạ mới chưa tô gì thì bỏ qua khi lưu. Đổi lớp của mặt nạ áp dụng cho mọi khung của vật đó và tạo mã vật mới, vì mã có tên lớp. Chỉ chọn được lớp có loại `mask2d`, hiện bộ lớp chung chỉ có Vehicle.

Lưu mask nhị phân không mất dữ liệu. Không dùng ảnh chụp canvas làm nhãn. Kiểm TC-14 bằng cách giải mã và đếm số pixel khác nhau, phải bằng 0. Hai ảnh có cùng tổng diện tích vẫn có thể khác vị trí. Nếu tệp tải lên thất bại, giữ nháp, không cập nhật tham chiếu nhãn.

## Bắt điểm và giảm đỉnh

**Snap to points of other objects** nằm trong ba chấm của Polygon và của More. Khi bật, điểm của đa giác, đường gấp khúc hoặc điểm rời nằm cách đỉnh hình khác dưới 9 px màn hình sẽ trùng đúng đỉnh đó, cả khi vẽ và khi kéo đỉnh. Góc hộp cũng được tính. Mặc định tắt, máy nhớ lựa chọn.

**Simplify** (Shift+I, trong Edit) bỏ các đỉnh gần như không đổi hình của đa giác hoặc đường gấp khúc. Sai lệch bắt đầu từ 1 px ảnh, tăng gấp đôi tới 16 px cho đến khi bớt được đỉnh. Bấm lại để bớt tiếp, mỗi lần là một bước hoàn tác. Lỗ bên trong giữ nguyên.

## Thẻ khung và hộp khối

**Tag** (Shift+T) là công cụ riêng trên cột trái, mô tả cả khung chứ không phải một vật, như Tag của CVAT. Mỗi dự án có danh sách Tag riêng, thuộc tính riêng, tách khỏi lớp vật thể. Quản lý khai báo ở mục **Frame tags** trên trang Create. Bấm Tag rồi chọn tên để gắn cho khung đang mở, mỗi Tag gắn một lần trong một khung. Tag nằm ở mục **Frame tags** của Results, tên hiện ở góc trên bên trái ảnh.

Tag lưu và xuất trong gói VAM với loại `tag2d`, chỉ thuộc khung được gắn, không nội suy, không gộp, tách hay nhóm. Nhãn `tag2d` cũ gắn theo lớp vật thể vẫn đọc và xuất được. Trang 2D Segmentation và 3D chưa có Tag.

Trang 2D không có công cụ vẽ hộp khối, Lead chốt ngày 31/12/2026. Nhãn `cuboid2d` đã có vẫn hiện, sửa và xuất được.

## Thiết lập hiển thị

Nút cuối cột trái có độ sáng, tương phản, làm mượt ảnh, độ dày viền, độ đậm, tên trên ảnh, kích thước khi vẽ, đường dóng theo chuột và lưới, lấy từ thiết lập của Xtreme1. **Color by** chọn tô theo lớp hoặc theo từng vật. Các lựa chọn chỉ đổi cách nhìn và được nhớ trên máy đang dùng, không đổi nhãn.

<a id="thanh-thoi-gian"></a>

## Trạng thái của vật trên thanh thời gian

Ở việc mới, track có mặt từ mốc đầu tới khi đánh dấu ra khỏi cảnh. Trước mốc đầu không có hộp. Việc ở chế độ `manual` chỉ hiện hộp tại mốc. Chuyển khung thì phần mềm tự lưu để các khung khác cập nhật ngay, trừ khi lần lưu đó xóa cả vật hoặc vẽ lại khung đã xóa vì cần người gán xác nhận. Chỉnh một hộp được tính sẽ tạo mốc mới. Phím O đánh dấu bị che và giữ hộp. Shift+O đánh dấu ra khỏi cảnh đến mốc hiện tiếp theo.

Delete xóa track ở mọi khung, hoặc xóa Shape ở khung của nó, luôn hỏi trước và hoàn tác được. Khung không thấy vật thì đánh dấu ra khỏi cảnh, không xóa riêng khung. Phím K bỏ mốc có mốc liền trước ở trong cảnh và cho phép tính lại. Kéo hộp sau khi bấm K thì giữ chỗ vừa kéo làm mốc. Gộp và tách coi hộp được tính mà người gán vừa kéo là mốc. Dấu loại theo khung có từ dữ liệu cũ, dữ liệu nhập hoặc khi tách vật, gỡ bằng cách xác nhận vẽ lại. Xem [mẫu và quy tắc khôi phục](../03_Data/09_Du_lieu.md).
