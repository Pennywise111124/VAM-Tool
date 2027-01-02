# 16 · Tự động hóa và kiểm tra chất lượng

[Mục lục](../README.md)

**Quy tắc chung.** Giữ gợi ý trong vùng nháp theo task, phiên bản đầu vào, thuật toán và tham số. Người gán có thể nhận từng vật, sửa, bỏ hoặc hủy cả đợt. Kiểm tra lại khóa và phiên bản khi nhận. Nếu người khác đã sửa, đánh dấu gợi ý cũ. Không để gợi ý chưa nhận xuất hiện trong bản xuất.

**Hiện trạng ngày 02/01/2027.** Đã có căn hộp khi kéo, nội suy hộp 2D và 3D, đánh dấu bị che, ra khỏi cảnh, tô màu theo độ cao và cường độ. Đã có QC tự động cho hộp 2D và 3D. Chưa có gợi ý AI trong việc VAM, sửa kích thước cả track, đổi phím. Máy chủ đã nhận nguồn nhãn, phiên bản mô hình và thời gian thao tác, trang vẽ đã gửi thời gian, quản lý xem ở tab Working time. Bài thử TC tương ứng chưa chấm chính thức.

## Căn hộp trong pc-tool

Kiểm tra [AIBox của v0.9.3](https://github.com/xtreme1-io/xtreme1/tree/v0.9.3/frontend/pc-tool/src/packages/pc-editor/utils/AIBox) ngay trong công cụ gốc. Chức năng đã bật, còn phải so với nhãn đối chứng theo FR-23.

E15 thử thuật toán riêng ở commit 810f7b2 với vùng kéo mô phỏng. Trên 25 mẫu xe có từ 100 điểm, IoU mặt bằng trung vị là 0,82 và IoU 3D là 0,66. Với 10 xe dưới 100 điểm, hai số giảm còn 0,48 và 0,39. Báo riêng từng nhóm. Đây là dữ liệu chọn ca thử, chưa phải kết quả TC-27 của bản tích hợp.

## Chức năng và điều kiện dừng

| FR | Luồng xử lý | Kiểm tra trước khi nhận |
|---|---|---|
| 18, 27, 31 | Chiếu hộp 3D qua camera theo [10 · Hình học và hệ tọa độ](../06_Geometry_HDMap/10_Hinh_hoc.md). Chiều ngược cần điểm LiDAR trong vùng ảnh, tách nền và ước lượng hộp nháp | Chỉ một khung 2D không xác định duy nhất độ sâu. Thiếu điểm thì cho gán tay. TC-32 yêu cầu 12/20 xe đạt độ khớp 0,70 |
| 23, 37 | Khoanh cụm điểm, lọc nền, gợi ý hướng và kích thước rồi hạ đáy | Cho chỉnh khi ở dốc. So với mẫu 25 xe ở TC-27 và 20 xe ở TC-42 |
| 24, 36, 38 | Nội suy hộp ảnh theo pixel cùng camera. Với hộp 3D, nội suy tâm và quaternion trong hệ thế giới theo [mục 10](../06_Geometry_HDMap/10_Hinh_hoc.md). Chép sang khung tiếp bằng vận tốc khi có mốc hợp lệ | Bỏ qua khung đã xóa riêng, kể cả khi xử lý cả lô. Giữ ID và khung chính. Bị che vẫn giữ hộp. Dừng tại outside=true đến mốc tái xuất hiện, không ghi đè khung sửa tay |
| 25 | Xem trước danh sách khung thay đổi lớp hoặc kích thước | Báo số thêm, sửa, bỏ qua. Nhận và hoàn tác theo cả lô 100 khung ở TC-30 |
| 26, 28, 29 | Tìm vật theo đoạn, dùng điểm bấm để khoanh vùng, lan mặt nạ tới khung kế | Dừng khi mất dấu, gặp nhãn tay hoặc diện tích đổi trên 50% trong cấu hình thử. Mô hình tắt thì báo rõ |
| 30, 32 | Gợi ý điểm từ hộp và kiểm tra quan hệ làn | Xem lại vùng chọn từ góc khác. Cạnh gần không mặc định được nối |
| 33–35 | Tùy chỉnh phím, ghi nguồn và thời gian, đồng bộ vật đang chọn ở các góc | Không kích hoạt khi nhập văn bản. Khôi phục góc nhìn khi thoát tập trung |

Nguồn gợi ý lưu riêng với trạng thái đã nhận. Khi sửa gợi ý AI, giữ nguồn `ai_edited` và phiên bản mô hình. Ghi cả thời gian chờ, sửa, duyệt và hủy để đo công bằng. Trường hợp lỗi giữa lô phải cho xem phần chưa xử lý và thử lại mà không nhân đôi vật.

## Từ nháp của mô hình tới nhãn

1. Trình vẽ gửi yêu cầu kèm `task_id`, `input_rev` và khung. Lần chạy dài trả `job_id`, theo dõi ở `GET /jobs/{j}`, lưu trong `vam_background_job`.
2. Kết quả là danh sách nháp, mỗi nháp có mã, `kind`, lớp, khung, `data`, điểm tin cậy và `model_version`. Nháp nằm ngoài nhãn và ngoài hàng đợi tự lưu, nên không vào bản xuất.
3. Người gán nhận nháp thì trình vẽ gửi PATCH bình thường với `source=ai`. Sửa trước hoặc sau khi nhận thì nguồn là `ai_edited`. Không thêm đường lưu riêng cho AI.
4. Nhãn tay ở khung đích luôn được giữ. Nháp có `input_rev` cũ hơn việc đang mở thì hiện là nháp cũ, phải xem lại từng cái.

SAM 2.1, SAM 3 và mô hình tìm vật trả cùng dạng nháp này, nên đổi mô hình không phải sửa trình vẽ.

## FR-34 · Ghi nguồn và tính thời gian

- `manual` là nhãn vẽ tay. `interpolated` là hình do máy chủ tính, chỉ đếm số lượng, không có thời gian và không gửi khi lưu. `ai` là gợi ý đã nhận nguyên dạng. `ai_edited` là gợi ý đã được người gán sửa. Lưu phiên bản mô hình cho hai nguồn AI. Dữ liệu ngoại nhập chưa rõ nguồn cần giữ thông tin gốc và tách khỏi ba nhóm đo.
- Nguồn ở mức track ghi cách tạo ban đầu. Với track có nhiều cách tạo, đối chiếu theo nhãn và khung trong lịch sử. Khung nội suy chưa xác nhận chỉ là kết quả tính. Không tăng số mốc để ghi nhận thống kê. Khi người dùng sửa, ghi nguồn trước và sau trong sự kiện.
- Tính `active_ms` từ khi bắt đầu thao tác tới khi kết thúc chỉnh sửa, trừ các khoảng dừng, chờ và mất tiêu điểm đã ghi. Gộp các khoảng chồng nhau. Khi một lệnh áp dụng cho nhiều nhãn, chia đều thời gian thao tác lô cho các nhãn bị thay đổi và giữ tổng để so lại. Không tính lại khi gửi lại cùng `client_op`.
- **Cách đo hiện tại**, `WorkClock` trong `frontend/shared/worktime.ts`. Thời gian từ lần sửa trước tới lần sửa này tính cho nhãn vừa sửa, gồm cả lúc tìm vật và chuyển khung khi tay còn cử động. Dừng tay quá 5 giây thì bỏ cả khoảng dừng. Rời tab, sang cửa sổ khác hoặc chỉ xem thì không tính. Sửa rồi hoàn tác mà nhãn không đổi thì không gửi. Riêng mặt nạ, hoàn tác xong vẫn được lưu lại nên vẫn có thời gian. Lúc chờ lưu mặt nạ không tính vì trang đang khóa. Khi gộp hoặc tách vật, nhãn không còn hình nào được đụng tới có thể là chưa đo.
- Máy chủ ghi NULL khi không có `active_ms`, từ V16. Các dòng cũ ghi 0 đã chuyển thành NULL vì trước đó trang vẽ chưa gửi.
- **Xem số đo** ở tab Working time của dự án, chỉ quản lý thấy. Chỉ tính nhãn của việc đang ở trạng thái nghiệm thu. Nhãn có một lần sửa chưa đo thì đếm là chưa đo, không lấy phần đo được làm số của cả nhãn. Mặt nạ tô lại thành nhãn mới trong cùng lần lưu vẫn giữ thời gian của lần tô trước. Xóa, lưu rồi mới vẽ lại thì mặt nạ cũ là công đã bỏ. Đổi lớp mặt nạ cũng vậy, vì vật có mã mới. Nhãn đã xóa để riêng thành công đã bỏ. Hộp nội suy không có thời gian thao tác nên không có dòng riêng, số hộp xem ở `GET /tasks/{t}/box-mode`. Phần duyệt và thời gian chờ chưa đo.
- Cộng thời gian theo nhãn đã nghiệm thu rồi tính trung vị riêng cho vẽ tay, AI và AI đã sửa. Tách phần người gán, phần duyệt, thời gian chờ và công đã bỏ. Với các giá trị 2, 6, 4 giây, trung vị là 4 giây. Với 2 và 6 giây, lấy trung bình của hai giá trị giữa, bằng 4 giây. Thiếu số liệu thì ghi chưa đo, không thay bằng 0.

## FR-19 · Kiểm tra tự động

Lỗi dữ liệu bị chặn ngay khi lưu: thiếu lớp, kích thước không dương, tọa độ không hợp lệ, trùng mã trong cùng khung và cảm biến. Cạnh làn mất đích phải chặn ở phần lưu bản đồ. QC kiểm bản đã lưu của hộp 2D và hộp 3D, chỉ cảnh báo, không sửa nhãn. Luật nằm trong `VamQualityRules.java`, đọc qua `GET /tasks/{t}/qc`.

| code | Cảnh báo khi | Ghi chú |
|---|---|---|
| size | Một cạnh hộp 3D lệch trên 10% so với trung vị các mốc của vật | Bỏ qua chênh dưới 5 cm để vật mỏng như biển báo không bị báo do rung tay. Chỉ có hai mốc thì nêu cả hai kích thước |
| heading | Hướng trong hệ thế giới đổi quá 50° mỗi giây giữa hai mốc, tức 5° ở 10 Hz. Thấp nhất 5°, cao nhất 90° | Người đi bộ xoay tại chỗ được nên giới hạn là 300° mỗi giây, thấp nhất 30°, cao nhất 90° |
| no_heading | Mặt trước hộp chĩa lên hoặc xuống | Không tự coi hướng bằng 0 |
| position | Quãng đi giữa hai mốc lệch quá 1 m so với cả tốc độ trước và sau đó | Giới hạn tăng theo thời gian với gia tốc 2 m/s². Cần từ ba mốc. Đúng ba mốc thì chỉ biết một trong ba bị lệch. Nhận nhầm mã giữa hai vật cũng hiện ở đây |
| same_place | Hai hộp 3D cùng lớp có tâm cách nhau trên mặt phẳng dưới 0,4 lần cạnh ngang ngắn nhất và lệch cao độ dưới nửa chiều cao hộp thấp hơn. Hoặc hai hộp ảnh cùng lớp, cùng camera, góc lệch không quá 5° so với bội số của 90°, IoU từ 0,9 | Một vật mang hai mã. Bỏ qua hộp mỏng dưới 0,4 m vì hai mặt biển báo nằm cùng chỗ |
| class | Cùng một mã nhưng khác lớp ở hai hình | |

Hướng và vị trí chỉ so giữa các mốc, vì khung nội suy luôn nằm giữa hai mốc. Không so qua khoảng vật ra khỏi cảnh. Khung thiếu tư thế xe được nêu trong `unchecked_frames`, không coi là sạch.

Khi còn cảnh báo, người gán sửa hoặc ghi lý do giữ nguyên lúc nộp. Máy chủ từ chối nộp khi còn cảnh báo hoặc khung chưa kiểm mà không có lý do. Lý do nằm trong lịch sử việc. QC lỗi thì việc chưa được nộp và nháp giữ nguyên.

**Đã đo ngày 31/12/2026** bằng [bài thử QC](../../code/tests/qc/README.md) trên hộp gốc của ba đoạn Waymo, 10 Hz, 1.000 lỗi cài sẵn mỗi loại cho kích thước, hướng, vị trí, nhầm mã và hộp trùng. Hai đoạn dùng để chọn ngưỡng, đoạn 10023947602400723454 dùng để chấm. Số liệu chuyển động của đoạn chấm đã được xem trước khi chốt giới hạn, nên cần chấm lại trên một đoạn mới.

| Đoạn | Hộp sạch | Báo nhầm | Bắt được mỗi loại |
|---|---|---|---|
| Chấm, 10 Hz | 18.633 | 0 | 1.000/1.000 |
| Chọn ngưỡng, 10 Hz | 7.013 và 3.075 | 0 và 3 hộp (0,1%) | 1.000/1.000 |

Mỗi lỗi chỉ tính là bắt được khi cảnh báo nằm đúng khung cài lỗi và không có sẵn trên nhãn sạch.

- **Lỗi thô** là: cạnh từ 0,6 m lệch từ 15%, hướng vượt giới hạn thêm ít nhất 15° (người đi bộ 30°), vị trí lệch từ 1,5 m, nhầm mã giữa hai vật cách nhau từ 1,5 m, hộp trùng lệch dưới 20% cạnh ngắn. Track ngắn hơn bốn mốc không dùng cho vị trí và nhầm mã. Với mốc thưa, mức cài của hướng và vị trí tăng theo thời gian, cách nhau 2 giây thì vị trí lệch từ 25,5 m.
- **Mốc thưa**, 0,5 tới 2 giây một mốc: tính cả mốc kề thì hướng bắt từ 993 trên 1.000, bốn loại còn lại bắt đủ. Đúng khung thì thấp nhất là kích thước, 810 trên 1.000, vì track chỉ có hai mốc không cho biết mốc nào sai. Báo nhầm cao nhất 0,86%.
- **Lỗi sát giới hạn** ở 10 Hz, 1.000 lỗi mỗi loại, số bắt đúng khung thấp nhất trong ba đoạn: kích thước lệch 10 tới 15% được 861, hướng 995, vị trí lệch 1 tới 1,5 m được 952, nhầm mã giữa hai vật bất kỳ kể cả gần nhau 926, hộp trùng kể cả vật mỏng 672. Lệch nhỏ hơn giới hạn thì QC không thấy, người duyệt vẫn phải xem.
- Việc 200 khung, 200 hộp mỗi khung mất khoảng 0,5 giây để kiểm, chưa tính lúc đọc nhãn.
- Chưa đo trên nhãn do người trong nhóm gán, và chưa đo hai luật class, no_heading trên dữ liệu thật.
- Hộp ảnh của Waymo có 2 cặp vật khác nhau chồng nhau từ 90%, nên same_place ở ảnh đôi khi báo nhầm.
- E11 kiểm 91 track, hướng có 0 cảnh báo nhầm trên 6.379 cặp trong mẫu. Với vật đứng yên cách hai mốc 4 giây, nội suy theo thế giới lệch trung vị 2,4 cm so với 214 cm theo hệ xe. Không suy rộng sang mọi vật chuyển động.
- Nhãn điểm, mặt nạ và bản đồ chưa có QC.
