# 14 · Hộp 3D và phân đoạn điểm

[Mục lục](../README.md)

## Tích hợp pc-tool

Giữ công cụ chọn và biến đổi hộp trong `frontend/pc-tool`. Khi khởi tạo đối tượng Three.js, đổi `[w,x,y,z]` của VAM thành `[x,y,z,w]` cho quaternion của trình vẽ. Khi lưu, đổi ngược và kiểm tra hệ trục theo [mục 10](../06_Geometry_HDMap/10_Hinh_hoc.md). Thử góc nghiêng quanh x và hộp gần ±180°. Nếu đường chuyển đổi hiện tại chỉ giữ yaw, lưu đủ quaternion trong dữ liệu VAM và khôi phục trực tiếp từ đó. Chặn ghi khi không bảo toàn được hướng.

## Ghép ảnh và điểm

[Mẫu cấu hình pc-tool](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/frontend/pc-tool/docs/camera_config.md) có bốn tham số nội tại cơ bản. Không mặc định bốn số này đã mô tả méo ảnh. Với ảnh gốc, truyền thêm mô hình và hệ số méo của từng camera, áp dụng sau phép chia phối cảnh theo [mục 10](../06_Geometry_HDMap/10_Hinh_hoc.md). Nếu hiển thị ảnh đã khử méo, dùng ma trận mới của ảnh đã hiệu chỉnh, không áp méo lần nữa.

Ghi `image_space` (raw hoặc rectified), phiên bản hiệu chuẩn, kích thước và thời điểm ảnh vào metadata. Khi sửa trên ảnh rectified, đổi hình về pixel ảnh gốc trước khi lưu theo mục 09, kiểm tra lại biên và điểm mẫu. TC-24 phải so hình chiếu và đáp án cùng hệ ảnh. Nếu chưa có phép đổi tin cậy, chỉ cho sửa trên ảnh gốc. Hiển thị cảnh báo khi chưa bù chuyển động.

**Hiện trạng ngày 31/12/2026.** Trình vẽ chiếu theo mô hình lỗ kim. Ở camera trước của ba đoạn Waymo, sai lệch p95 là 10,90, 7,61 và 4,78 px, vượt hoặc sát ngưỡng 5 px. Hàm `project()` trong `code/tools/waymo_sang_xtreme1.py` đã bù chuyển động, đưa p95 xuống dưới 1 px, nhưng chưa đưa vào trình vẽ.

## Nén đám mây điểm để hiển thị

Thử `PCD binary_compressed` trước theo [PCDLoader.ts](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/frontend/pc-tool/src/packages/pc-render/loader/PCDLoader.ts). Giữ thứ tự gốc, trường x, y, z theo mét và intensity dạng float32. Nén không mất thêm độ chính xác so với các trường float32 đầu vào. Ghi riêng sai số nếu chuyển từ kiểu có độ chính xác cao hơn. Không dùng giá trị cường độ đã đổi màu trên giao diện làm dữ liệu gốc.

Với 160.000 điểm và bốn trường 4 byte, phần dữ liệu chưa nén là 2.560.000 byte. Cần giảm hơn 3,2 lần để cả tệp kèm header còn tối đa 800.000 byte. Đo số byte thực và thời gian giải nén trên từng mẫu. So thứ tự sau giải nén, tọa độ float32 và nhãn theo chỉ số trước giảm mẫu. Nếu quá ngưỡng, đánh trượt phần dung lượng TC-43 và báo số thực đo. Không bớt điểm để đủ ngưỡng.

## Vùng nhìn và tọa độ

Đám mây điểm gồm mã khung, danh sách điểm theo trật tự nguồn và thuộc tính hiển thị. Ánh xạ mỗi điểm hiển thị về chỉ số gốc trước mọi lọc, giảm mẫu hoặc sắp xếp. Đổi khung phải hủy kết quả tải cũ. Vùng chính xoay tự do. Ba vùng phụ dùng cùng một hộp được chọn.

| Góc | Điều chỉnh chính | Thành phần giữ nguyên khi kéo trong mặt phẳng |
|---|---|---|
| Trên | Vị trí x,y, chiều dài, rộng và hướng | z, chiều cao |
| Bên theo trục dọc vật | Chiều dài, chiều cao và đáy | Bề rộng |
| Trước theo trục ngang vật | Chiều rộng, chiều cao, căn hai mép | Chiều dài |

## Khung camera

Mỗi camera có nút kéo đổi chỗ và tắt ở bên trái, nút mắt ở bên phải. Trong khung nhỏ, lăn chuột để phóng tại con trỏ và kéo để di ảnh, hộp chiếu đi theo. Khi ảnh đã phóng hoặc di thì có nút đưa về vừa khung. Bấm đúp để mở ảnh lớn, nút X ở góc phải để đóng.

Kéo mép khung camera và mép ba góc nhìn phụ để đổi kích thước, hoặc Tab tới mép rồi dùng phím mũi tên. Bấm đúp hoặc Enter để về cỡ thường. Kích thước không vượt quá phần cửa sổ còn trống, cửa sổ nhỏ thì hai khung tự thu lại để chừa chỗ cho vùng 3D.

## Hộp 3D

Nhấn F rồi kéo một vùng quanh cụm điểm, hộp tự khít theo điểm. Công cụ còn cách khác là bấm một điểm để đặt hộp cỡ có sẵn. Kiểm tra mũi hộp theo hướng di chuyển. Sửa ở cửa sổ phụ và đồng bộ ảnh chiếu theo [10 · Hình học và hệ tọa độ](../06_Geometry_HDMap/10_Hinh_hoc.md). Kéo một cạnh giữ cố định cạnh đối diện. Ví dụ tăng mặt trước 0,4 m theo chiều dài thì tâm dịch 0,2 m cùng hướng và chiều dài tăng 0,4 m. Không đổi mã khi chọn qua camera.

Khi kiểm TC-15, lưu và đọc lại một hộp ở góc gần ±180°. Đo chênh vị trí, từng kích thước và sai lệch toàn bộ hướng bằng quaternion theo [mục 10](../06_Geometry_HDMap/10_Hinh_hoc.md). Giới hạn dưới 1 mm và 0,01°. Tách kết quả này khỏi sai số cảm nhận của người vẽ. Không dùng bản nén mất độ chính xác để ghi tọa độ gốc.

**Giới hạn đã biết.** Trình vẽ giữ hướng hộp bằng ba góc Euler. Hộp dốc gần 90° có thể lệch khoảng 0,01° sau ba lần bấm K, sát ngưỡng ở trên. Muốn hết hẳn thì trình vẽ phải giữ quaternion.

## Nhãn điểm

**Hiện trạng ngày 31/12/2026.** Mở được việc điểm để xem. Chưa vẽ được, máy chủ từ chối lưu loại nhãn này. Các bước dưới là yêu cầu cho người làm.

1. Khoanh vùng hoặc dùng hộp làm bộ lọc. Hiện tùy chọn chỉ điểm nhìn thấy hoặc xuyên sâu, mặc định chỉ phần nhìn thấy. Kiểm tra lại từ bên để tránh lấy mặt đường.
2. Chọn thêm, bớt, đảo chọn trong vùng giới hạn. Nếu điểm đã thuộc vật khác, hiển thị số xung đột và yêu cầu xác nhận trước thay.
3. Gán lớp và mã cá thể. Ví dụ điểm 2, 7, 18 của c42 thuộc xe 17. Ghi vào tệp điểm của khung theo chỉ số gốc, gửi kèm danh sách các vật có đổi theo [mục 09](../03_Data/09_Du_lieu.md#tep-diem). Nếu tệp điểm nguồn đã đổi, kiểm tra phiên bản và thứ tự điểm trước khi áp lại nhãn.
4. Đọc lại 1.000 điểm ở TC-16, so từng bộ chỉ số, lớp và cá thể. Đổi nhãn của hai điểm vẫn phải bị phát hiện. Hoàn tác một lượt chọn khôi phục toàn bộ tập trước đó.

Thử 1.000 điểm định danh ở TC-16 và đo riêng FPS của đám mây 160.000 điểm ở TC-44. Mẫu chỉ số sau giảm điểm không được dùng để xuất nhãn.

**Phạm vi.** Bảy lớp: xe, người đi bộ, xe đạp có người đi, biển báo, mặt đường, nhà, cây, theo [mục 04](../01_PM_BA/04_Ke_hoach.md#diem-hdmap). Trình vẽ đặt trong thư mục `points/` theo [mục 18](../00_Dung_chung/18_Quy_uoc.md). Điểm chưa gán giữ giá trị 0, không báo lỗi khi nộp.

## Trạng thái của vật trên thanh thời gian

Giống trang 2D, xem [mục 13](../04_Frontend_2D/13_Editor_2D.md#thanh-thoi-gian).
