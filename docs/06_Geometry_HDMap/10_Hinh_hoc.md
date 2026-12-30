# 10 · Hình học và hệ tọa độ

[Tất cả vai trò](../README.md) · [Thư mục này](README.md) · Triển khai VAM trên Xtreme1 v0.9.3 · Đợt 1

## Quy ước trước khi viết mã

Đặt `T_A_B` là ma trận 4×4 biến điểm cột từ hệ B sang A. Tọa độ 3D tính bằng mét, góc bằng radian, thời gian bằng micro giây. Hệ xe VAM có x hướng trước, y trái, z lên. Hệ ảnh có u sang phải, v xuống. Trước khi chiếu, đổi tọa độ camera sang hệ quang học có trục z hướng về phía trước. Lưu quy ước gốc và phép đổi trong metadata.

| Đầu vào | Phép tính | Kiểm tra nhỏ |
|---|---|---|
| Điểm LiDAR | p_ego = T_ego_lidar × p_lidar | Nếu đầu đọc đã trả tọa độ xe thì bỏ phép đổi này |
| Điểm xe tại t | p_world = T_world_ego(t) × p_ego | Xe ở (10,0,0), không xoay, điểm (2,1,0) thành (12,1,0) |
| Điểm thế giới | p_ego = inverse(T_world_ego(t)) × p_world | Xe đi thêm 1 m, vật đứng yên còn (1,1,0) trong hệ xe |
| Điểm camera | p_cam = inverse(T_ego_cam) × p_ego | Chỉ dùng khi T_ego_cam đã tính đúng trục quang học. Loại điểm sau camera |

## Hướng của hộp 3D

Dùng `rotation=[w,x,y,z]` là quaternion đơn vị quay chủ động từ trục vật sang trục xe, như [gói nhãn](../03_Data/09_Du_lieu.md). Dùng tích Hamilton, toán hạng bên phải tác động trước. Kiểm tra bốn số hữu hạn, từ chối vector không và sai lệch chuẩn ngoài dung sai số. Cho phép sai số chuẩn tối đa 0,000001 trước khi chuẩn hóa lại. Chuyển thứ tự thành [x,y,z,w] chỉ ở biên thư viện yêu cầu thứ tự đó, đổi ngược khi lưu.

Hướng trên mặt đường (yaw) chỉ dùng cho giao diện, QC hướng và định dạng đích cần một góc. Từ ma trận R của quaternion, lấy atan2(R[1,0],R[0,0]) nếu trục dọc có hình chiếu ngang đủ lớn. Nếu không xác định được thì báo thiếu hướng cho QC, không đặt mặc định 0°. Khi xoay quanh trục đứng của xe một góc δ, nhân quaternion thay đổi ở bên trái với hướng cũ, giữ độ nghiêng. Nguồn chỉ cung cấp yaw θ cho hộp thẳng đứng mới dùng [cos(θ/2),0,0,sin(θ/2)].

## Chiếu hộp lên ảnh

Lấy 8 tổ hợp dấu của v=(±dài/2, ±rộng/2, ±cao/2). Với mỗi đỉnh tính `p_ego = center + R(rotation) × v`. Dùng đủ ba trục xoay kể cả khi xe ở dốc. Chọn tư thế và vị trí vật ứng với thời điểm chụp. Cắt cạnh đi qua mặt phẳng gần trước phép chia. Chuẩn hóa x=X/Z, y=Y/Z, áp dụng méo đúng camera, rồi u=fx·x+cx, v=fy·y+cy. Ví dụ không méo với (1,2,10), fx=fy=500, tâm ảnh (320,240), kết quả (370,340). Bao các điểm nhìn thấy, cắt theo ảnh. Nếu không còn phần nhìn thấy thì không sinh hộp 2D.

### Bù chuyển động cho hộp tự vẽ

Đổi tâm hai mốc hợp lệ liền kề của cùng track sang hệ thế giới bằng pose tại từng mốc. Ưu tiên hai mốc bao quanh thời điểm cần đo, không vượt qua khoảng outside hoặc đổi mã. Dùng giây cho công thức, chia chênh lệch timestamp_us cho 1.000.000.

- `v = (P₂ − P₁) / (t₂ − t₁)` với `t₂ > t₁`. Tâm tại lúc chụp là `P_camera_time = P_lidar_time + v × (t_camera − t_lidar)` trong hệ thế giới. Không cộng vận tốc xe lần thứ hai.
- Đổi tâm và tám đỉnh sang hệ camera bằng nghịch đảo tư thế xe tại t_camera rồi ngoại chuẩn camera. Khi chỉ bù tịnh tiến, giữ hướng thế giới của hộp tại thời điểm LiDAR. Ghi rõ xấp xỉ này khi xe quay. Không bù lần hai nếu nguồn đã quy về thời điểm chụp.
- Thiếu mốc vận tốc hợp lệ thì tạm dùng v bằng 0 và hiện “Chưa bù chuyển động”. Thiếu tư thế cần thiết hoặc hiệu chuẩn thì dừng chiếu và báo thiếu dữ liệu. Không gộp trường hợp thiếu dữ liệu vào kết quả chính xác đã xác minh.
- Thử tâm (10,0,0) m, vận tốc (10,0,0) m/s và camera chụp muộn 50.000 µs. Tọa độ x phải thành 10,5 m, dịch +0,5 m. Chụp sớm cùng khoảng thì dịch −0,5 m.

### Hệ ảnh và sai số

Đo sai lệch lớn nhất của bốn cạnh theo từng hộp rồi tính trung vị và p95. E11 đo 445 hộp trên 5 khung, 2 đoạn. Trung vị 0,19 px, p95 3,66 px. Nhầm tâm hộp thành tâm đáy cho trung vị 42,27 px. Thiếu hiệu chuẩn phải báo tên camera, không dùng ma trận đơn vị thay thế.

## Nội suy và bản đồ

**Tuần 1** chỉ hiển thị hộp đã lưu theo [mục 09](../03_Data/09_Du_lieu.md). **Tuần 2** tính khi bật nội suy và khung không bị loại. Giữa hai mốc hiện thì nội suy như dưới đây. Sau mốc cuối hoặc trước mốc outside thì giữ hình của mốc trước, với hộp 3D là giữ nguyên tâm và hướng trong hệ thế giới. Không đi qua mốc outside, không ghép khác vật hoặc camera. Nếu khung hoặc mốc thiếu tư thế xe, coi xe đứng yên và tính trong hệ xe, đồng thời nhắc người gán kiểm tra.

1. Với t0 < t < t1, lấy a=(t−t0)/(t1−t0). Hộp ảnh nội suy tuyến tính x, y, w, h trong cùng camera theo thời gian. Hộp 3D đổi hai tâm sang thế giới, lấy (1−a)P0+aP1 rồi đổi về xe ở t. Kích thước dùng giá trị riêng của từng mốc nếu có, nếu thiếu dùng kích thước chung, sau đó nội suy từng chiều.
2. Đổi hướng tại mỗi mốc sang thế giới bằng `q_world_box = q_world_ego × q_ego_box`. Nếu tích vô hướng hai quaternion âm, đổi dấu quaternion thứ hai. Dùng SLERP theo cung ngắn với hệ số a. Khi hai hướng gần trùng, dùng tổ hợp tuyến tính rồi chuẩn hóa để tránh chia cho số gần 0.
3. Đổi kết quả về xe bằng `q_ego_box(t) = inverse(q_world_ego(t)) × q_world_box(t)` và chuẩn hóa. Khi chỉ có xoay ngang, từ 179° sang −179° phải đi qua ±180°. Với hộp nghiêng vẫn giữ đủ hướng trong không gian.

**Kiểm tra độc lập.** Dùng `2 × acos(clamp(abs(dot(q1,q2)),0,1))` cho hai quaternion đã chuẩn hóa, đổi radian sang độ để so ngưỡng 0,01°. Hai dấu q và −q cho cùng hướng. Với hộp dài 4, rộng 2, cao 2 m, tâm tại gốc, thử quay 90° quanh x bằng [√0,5, √0,5, 0, 0]. Đỉnh (2,1,1) phải thành (2,−1,1). Nếu chỉ dùng yaw, đỉnh không đổi và phép thử thất bại.

Đối với bản đồ, trình nạp ghi rõ phép hiệu chỉnh map_pose_offset đã áp dụng cho lớp nào. Chỉ hiệu chỉnh một lần theo quy ước nguồn. So khoảng cách cao độ tim làn với điểm mặt đường gần trong bán kính đánh giá. E11 khung thứ ba có trung vị 10,6 cm trước hiệu chỉnh và 3,8 cm sau hiệu chỉnh trong vùng 25 m. Thử lại trên đoạn được chọn.

Dùng cùng ví dụ số cho Java, Python và TypeScript. Thử ma trận đơn vị, tịnh tiến, xoay 90°, biến đổi đi rồi về và timestamp trùng. So trên số gốc, tách sai số hiển thị do nén.
