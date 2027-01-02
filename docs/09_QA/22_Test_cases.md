# 22 · Bộ ca kiểm thử và biên bản

[Mục lục](../README.md)

## Cách lập biên bản

Dùng [phiếu CSV 50 ca](Mau_nghiem_thu.csv) và [quy tắc tính kết quả](21_Test_plan.md). Mỗi ca chỉ có một kết luận, kể cả khi phải chạy nhiều lần.

Mỗi lượt dùng bản sao dữ liệu có thể khôi phục. Ghi mã lần chạy, ngày, người kiểm tra, commit, cấu hình, mã mẫu và kết quả. Với ca có nhiều nhánh, mọi nhánh phải đạt. Sau thử, đối chiếu dữ liệu gốc, đóng phiên thử và tách log theo mã ca. Khi bị chặn ghi phụ thuộc thiếu. Không điền Đạt từ số liệu Phase 1.

## Mốc v0.5

<a id="tc-01"></a>

### TC-01 · FR-01, FR-03 · Mức A

1. **Chuẩn bị** — Tạo phiên hợp lệ, phiên hết hạn và tài khoản thử.
2. **Thực hiện** — Đăng nhập qua Xtreme1 với mật khẩu đúng, sai và phiên hết hạn. Đăng xuất ở từng giao diện rồi kiểm tra lại quyền trên đường gốc và đường VAM. Kiểm tra cách lưu mật khẩu. Đăng nhập lần đầu bằng tài khoản Lead vừa cấp, đổi mật khẩu tạm, rồi thử lại mật khẩu tạm.
3. **Đối chiếu** — Đăng xuất, quay lại trang cũ, kiểm tra quyền đọc và cách lưu thông tin tài khoản mà không đưa bí mật vào log.

**Đạt khi** — Đăng nhập đúng thành công. Sai mật khẩu hoặc phiên hết hạn bị chặn. Sau đăng xuất, nút Back không làm lộ dữ liệu và yêu cầu dùng phiên cũ bị từ chối. Không thấy mật khẩu gốc. Mật khẩu tạm không cấp phiên nào và hết tác dụng sau khi đổi.

<a id="tc-02"></a>

### TC-02 · FR-02, FR-04 · Mức A

1. **Chuẩn bị** — Hai dự án độc lập, bốn vai ở dự án A.
2. **Thực hiện** — Khi bốn người ở A chưa có quyền tại B, cho từng người thử ghi vào việc của B. Sau đó giao người gán ở A làm duyệt 1 của một việc khác ở B.
3. **Đối chiếu** — Đối chiếu phiên bản B trước và sau. Đến lượt duyệt 1 tại B, thử tạo góp ý và thử sửa nhãn. Kiểm tra lại quyền gán ở A. Trên bản thử riêng, thử đăng ký khi tắt và dùng tài khoản không phải quản trị viên yêu cầu xóa một tài khoản giả. Sau khi thu hồi quyền tại B, mở lại link tệp cũ.

**Đạt khi** — Mọi thao tác ghi ngoài dự án và xóa người dùng sai quyền bị chặn với 403. Không tạo tài khoản khi đã tắt đăng ký. Link cũ không trả byte tệp khi mất quyền. Người có hai vai tạo được góp ý tại B, không sửa được nhãn tại B và vẫn gán được ở A khi giữ khóa.

<a id="tc-03"></a>

### TC-03 · FR-05 · Mức A

1. **Chuẩn bị** — Ba tài khoản hợp lệ và một nhiệm vụ chưa giao.
2. **Thực hiện** — Giao cùng một người vào hai vai của một task.
3. **Đối chiếu** — Thử từng cặp trùng, sau đó giao lại với ba mã riêng.

**Đạt khi** — Từng cặp trùng bị từ chối. Ba người hợp lệ được giao đúng vai.

<a id="tc-04"></a>

### TC-04 · FR-06 · Mức A

1. **Chuẩn bị** — 20 việc độc lập. Mỗi việc có một người gán và hai người duyệt khác nhau. Có thể dùng lại bộ ba giữa các việc.
2. **Thực hiện** — Với từng việc, nộp → vòng 1 trả → sửa, trả lời, nộp → vòng 1 đóng lỗi và chuyển → vòng 2 trả → sửa, trả lời, nộp → vòng 1 chuyển → vòng 2 đóng lỗi và nghiệm thu. Phân bổ để mỗi loại có ít nhất một việc.
3. **Đối chiếu** — Đếm lịch sử theo từng việc, đối chiếu người nhận sau từng lần trả và nộp lại.

**Đạt khi** — 20/20 công việc chuyển đúng bước, đúng người ở mọi lượt.

<a id="tc-05"></a>

### TC-05 · FR-07 · Mức A

1. **Chuẩn bị** — Mỗi vòng có một lỗi do chính vòng đó tạo.
2. **Thực hiện** — Annotator thử đóng issue. Reviewer 2 thử đóng issue của vòng 1.
3. **Đối chiếu** — Đọc trạng thái sau thao tác sai quyền rồi kiểm tra đúng người đóng được.

**Đạt khi** — Hai lần đóng sai vai đều bị từ chối với 403, trạng thái lỗi và phiên bản giữ nguyên. Người duyệt đúng vòng đóng được khi đến lượt.

<a id="tc-06"></a>

### TC-06 · FR-07 · Mức A

1. **Chuẩn bị** — Lỗi I1 của vòng 1 và I2 của vòng 2.
2. **Thực hiện** — Kiểm tra riêng điều kiện qua vòng 1 và nghiệm thu vòng 2.
3. **Đối chiếu** — Ở vòng 1, thử chuyển lúc I1 mở, đã trả lời, rồi đã đóng. Tại vòng 2 tạo I2 và trả bài. Thử nộp khi I2 còn mở, trả lời rồi nộp lại qua vòng 1. Thử nghiệm thu trước và sau khi vòng 2 đóng I2.

**Đạt khi** — Vòng 1 chặn I1 chưa đóng hoặc bất kỳ lỗi mở. Khi I1 đóng và I2 đã trả lời thì cho chuyển tiếp. Vòng 2 chỉ nghiệm thu khi mọi lỗi đã đóng.

<a id="tc-07"></a>

### TC-07 · FR-08 · Mức A

1. **Chuẩn bị** — Một việc đã nghiệm thu thuộc từng loại.
2. **Thực hiện** — Cả 4 vai sửa nhãn đã nghiệm thu, qua giao diện và gọi thẳng API.
3. **Đối chiếu** — So dữ liệu và bản băm sau thao tác qua UI, API, tải tệp và nhập lại. Thử cả đường lưu gốc Xtreme1 và đường ghi VAM ở [mục 06](../02_Backend/06_Tich_hop_Xtreme1.md) trên bản sao.

**Đạt khi** — Không vai nào thay đổi được bản nghiệm thu. PATCH VAM mới của người gán trả 423 TASK_ACCEPTED, các vai chỉ xem nhãn nhận 403. Bản băm trước và sau giống nhau.

<a id="tc-08"></a>

### TC-08 · FR-08, FR-09 · Mức A

1. **Chuẩn bị** — Ghi mã và băm của lần duyệt đầu.
2. **Thực hiện** — Người gán thử mở lại. Quản lý thử bỏ trống lý do, sau đó nhập lý do, mở lại và giao sửa. Nộp qua hai vòng để nghiệm thu lần hai.
3. **Đối chiếu** — Mở lại có lý do, sửa một vật và so hai bản riêng.

**Đạt khi** — Hai lần mở đầu bị từ chối. Có hai bản nghiệm thu riêng, bản cũ giữ nguyên SHA-256. Dựng lại được người thực hiện, thời điểm, lý do và thứ tự từng bước.

<a id="tc-09"></a>

### TC-09 · FR-05, FR-06 · Mức A

1. **Chuẩn bị** — Người gán đã lưu ít nhất một lần.
2. **Thực hiện** — Người từng sửa nhãn được giao làm reviewer sau khi đổi người.
3. **Đối chiếu** — Đổi người gán trước rồi thử đưa người cũ vào từng vai duyệt.

**Đạt khi** — Cả hai lần giao vai duyệt cho người từng sửa đều bị từ chối. Phân công hiện hành và lịch sử sửa không đổi.

<a id="tc-10"></a>

### TC-10 · FR-12 · Mức A

1. **Chuẩn bị** — Một đoạn Waymo được phép sử dụng, hình và nhãn từ bản v2, bản đồ từ bản v1 cùng mã đoạn, và bản sao thử thiếu hiệu chuẩn FRONT. Nếu chỉ có cảnh giả lập, kiểm tra được luồng nhưng ghi ca dữ liệu thật là bị chặn.
2. **Thực hiện** — Nạp đoạn đủ. Thử nạp bản thiếu hiệu chuẩn dưới mã nguồn thử riêng để tránh bỏ qua bước kiểm tra do phát hiện trùng.
3. **Đối chiếu** — So số khung với nguồn và tên cảm biến báo lỗi, kiểm tra không chiếu sai.

**Đạt khi** — Đoạn đủ khớp số khung với nguồn. Đoạn lỗi báo đúng FRONT, không tạo hình chiếu sai và không ghi đè đoạn tốt trước đó.

<a id="tc-11"></a>

### TC-11 · FR-13, FR-15 · Mức A

1. **Chuẩn bị** — Hai thiết bị khác phiên, cùng dự án.
2. **Thực hiện** — Tạo hai xe a17, a18 cùng khung trên máy A. Chỉ sửa a17, mở lại trên máy B. Thử tương tự trong image-tool và pc-tool. Dùng dataset thử độc lập ngoài phạm vi VAM để kiểm tra lại chức năng lưu gốc. Đổi phân loại khung trên bản sao, kiểm tra các vật vẫn còn. Kiểm tra thêm một làn cùng đoạn khi chuyển khung.
3. **Đối chiếu** — Buộc tải lại ở B, so ID, thời điểm và tọa độ với dữ liệu A.

**Đạt khi** — Trong hai nhãn, chỉ a17 tăng phiên bản. a18 giữ nguyên mã, mốc, hình học và phiên bản. Đường lưu gốc vẫn hoạt động trên dataset thử độc lập. Tra được thời điểm và hệ tọa độ từ dữ liệu khung. Làn gắn đúng đoạn và mã làn.

<a id="tc-12"></a>

### TC-12 · FR-14, FR-38 · Mức A

1. **Chuẩn bị** — Dự án thử có đủ 5 loại và bản sao độc lập. Dùng [mẫu khung 40–43](../03_Data/09_Du_lieu.md) cho hộp 2D và 3D.
2. **Thực hiện** — Xuất gói VAM từ bản nghiệm thu và nhập vào dự án thử trống có cùng nguồn. So từng nhãn. Với bản sao khác, đặt cả hai cờ true ở mốc 43 rồi nhập. Gửi cùng cặp qua PATCH trên một việc đang gán còn khóa. Kiểm chế độ gán tay qua API hoặc bằng phiên chỉ xem, vì trình vẽ tự bật nội suy khi người gán có khóa sửa.
3. **Đối chiếu** — So theo khóa nguồn, từng quan hệ và báo cáo chênh lệch. Không sửa bản nghiệm thu nguồn.

**Đạt khi** — 100% nhãn hợp lệ, track và quan hệ làn giữ nguyên. Cờ cùng đúng được nhập thành outside=true, occluded=false kèm cảnh báo ghi giá trị cũ, mã vật và khung. PATCH trực tiếp bị từ chối với 422, không tăng phiên bản. Cả hai track giữ đúng các mốc 40, 42, 43, đủ hai cờ ở mỗi mốc. Ở chế độ gán tay, khung 41 báo “Chưa gán”, không vẽ hộp và không tự tạo mốc khi mở lại.

**Thử thêm trên bản sao của cả hai track.** Tạo thủ công một mốc tại 41, lưu, rồi xóa riêng 41 bằng API với `scope=frame`. Xuất và nhập lại sang dự án trống. Kiểm tra `excluded_frames=[41]`, hai mốc 40 và 42 giữ nguyên hình học, 42 vẫn bị che, 43 vẫn outside. Thử hoàn tác trên bản làm việc còn lịch sử và xác nhận khôi phục đúng hình học, cờ và mảng loại rỗng. Gói có cùng khung trong cả hai danh sách phải bị từ chối. Gói thiếu khung trong `frames.jsonl`, ghi một khung hai lần hoặc trùng mã việc trả 400.

<a id="tc-13"></a>

### TC-13 · FR-16a · Mức A

1. **Chuẩn bị** — Ảnh đã biết tọa độ bốn cạnh.
2. **Thực hiện** — Box 2D: vẽ, phóng to, đổi cỡ cửa sổ, mở lại.
3. **Đối chiếu** — Đo sai lệch lớn nhất ở tỷ lệ phóng khác nhau.

**Đạt khi** — Lệch dưới 0,5 pixel.

<a id="tc-14"></a>

### TC-14 · FR-16b · Mức A

1. **Chuẩn bị** — Mask 10×10 có lỗ 2×2.
2. **Thực hiện** — Vẽ đa giác, dùng cọ phủ đủ 100 pixel rồi tẩy 4 pixel giữa. Lưu, tải lại từ máy khác.
3. **Đối chiếu** — So ma trận, 96 pixel bật và lỗ đúng vị trí.

**Đạt khi** — Khớp cả 100 pixel với đáp án. Lỗ 2×2 ở đúng vị trí. Đã thử đủ đa giác, cọ và tẩy.

<a id="tc-15"></a>

### TC-15 · FR-16c · Mức A

1. **Chuẩn bị** — Hộp có hướng sát 180 độ.
2. **Thực hiện** — Box 3D: xoay, dời, đổi kích thước, mở lại.
3. **Đối chiếu** — So tâm, ba chiều và góc chuẩn hóa theo cung ngắn.

**Đạt khi** — Lệch dưới 1 mm và 0,01°. Dùng thêm [hộp nghiêng 90° quanh x](../06_Geometry_HDMap/10_Hinh_hoc.md), so tám đỉnh và sai lệch quaternion sau mở lại. Đổi dấu cả bốn thành phần phải cho sai số góc bằng 0. Từ chối quaternion bằng 0.

<a id="tc-16"></a>

### TC-16 · FR-16d · Mức A

1. **Chuẩn bị** — Tệp có mã điểm ổn định và đáp án cho 1.000 điểm, gồm ít nhất hai cá thể cùng lớp và hai lớp khác nhau.
2. **Thực hiện** — Gán lớp cho 1.000 điểm, mở lại.
3. **Đối chiếu** — So từng chỉ số, lớp và cá thể. Đổi chéo hai nhãn để xác nhận bộ so phát hiện.

**Đạt khi** — Đúng cả 1.000 bộ chỉ số, lớp và mã cá thể. Không có điểm thừa.

<a id="tc-17"></a>

### TC-17 · FR-16e · Mức A

1. **Chuẩn bị** — Bốn làn A, B, C, D theo [bảng đối chứng ở mục 15](../06_Geometry_HDMap/15_HDMap.md).
2. **Thực hiện** — Vẽ A→B→C và nhánh A→D, sửa một đỉnh và một vạch rồi lưu. Mở lại, xóa B rồi xuất và nhập lại.
3. **Đối chiếu** — So cả chiều ngược và cạnh A→D sau tải lại. Lấy mốc phiên bản ngay trước khi xóa. Kiểm tra task_rev tăng 1, A, B, C mỗi mã tăng 1, D giữ nguyên. So mã M1 và hình học sau nhập lại.

**Đạt khi** — Trước khi xóa có 3 cạnh, đúng đỉnh và vạch đã sửa. Sau khi xóa chỉ còn A→D, chiều ngược khớp, C còn nguyên và không còn tham chiếu tới B.

<a id="tc-18"></a>

**TC-18 có hai ca mức A chấm riêng.** Dùng một người gán hợp lệ trên nhiệm vụ đang gán. Tách hai nguyên nhân bằng cách chỉ làm sai một điều kiện mỗi ca. Khôi phục dữ liệu thử độc lập trước mỗi lượt.

<a id="tc-18a"></a>

### TC-18A · FR-21 · Mức A · Khóa cũ

1. **Chuẩn bị** — Tab A giữ khóa L1 cho task 12, task_rev 8, a17 có rev 5. Ngừng gia hạn và dùng đồng hồ thử cho L1 hết hạn. Tab B của cùng tài khoản nhận L2. Không thay đổi nhãn.
2. **Thực hiện** — A gửi PATCH bằng L1, client_op mới và đúng phiên bản hiện tại. Đọc lại nhãn, phiên bản và chủ khóa. Sau đó B lưu bằng L2 với một client_op khác.
3. **Đối chiếu** — Trước khi B lưu, A phải nhận 423 LEASE_INVALID. L2 còn hiệu lực, hình học, cờ và phiên bản giữ nguyên. Không có event sửa nhãn từ A. B vẫn lưu được và chỉ tăng phiên bản một lần.

**Đạt khi** — 20/20 lượt từ chối đúng khóa cũ và chấp nhận khóa hiện hành. Nếu L1 hết hạn mà không có người giữ khóa, A vẫn phải xin lại khóa trước khi ghi.

<a id="tc-18b"></a>

### TC-18B · FR-21 · Mức A · Phiên bản cũ

1. **Chuẩn bị** — Một tab giữ một khóa hợp lệ xuyên suốt. Tạo hai yêu cầu cập nhật cùng nhãn từ task_rev 8 và base_rev 5, khác nội dung và client_op.
2. **Thực hiện** — Thử 10 lượt lần lượt và 10 lượt đồng thời. Không tái sử dụng client_op giữa các lượt. Mỗi lượt bắt đầu từ bản mẫu độc lập.
3. **Đối chiếu** — Đúng một yêu cầu trả 200, yêu cầu còn lại trả 409 STALE_REV. Máy chủ giữ nguyên nội dung lần thành công, task_rev 9, rev 6 và đúng một sự kiện sửa. Gửi lại đúng yêu cầu đã thành công với cùng client_op phải trả kết quả cũ, không tăng phiên bản.

**Đạt khi** — 20/20 lượt đạt cả kiểm tra phản hồi và đọc lại dữ liệu. Nếu khóa hết hạn giữa lượt thì ghi lượt không hợp lệ và chạy lại, không tính 423 là xung đột phiên bản.

<a id="tc-19"></a>

### TC-19 · FR-20, FR-21 · Mức A

1. **Chuẩn bị** — Người gán giữ khóa và người duyệt có quyền xem cùng nhiệm vụ.
2. **Thực hiện** — Người thứ hai mở task đang có người sửa.
3. **Đối chiếu** — Thử thêm hai người gán trên hai việc 12 và 13 theo mục 06. Với trường hợp người duyệt mở cùng nhiệm vụ, máy thứ hai không được cấp khóa sửa. Nếu người duyệt thử ghi trực tiếp, máy chủ từ chối vì sai quyền (403) và giữ nguyên phiên bản.

**Đạt khi** — Chỉ xem được trên cùng nhiệm vụ, thấy tên người đang sửa. Hai nhiệm vụ độc lập 12 và 13 cùng tham chiếu dataId 806 phải lưu được đồng thời, không tạo khóa data_edit gốc.

<a id="tc-20"></a>

### TC-20 · FR-20 · Mức A

1. **Chuẩn bị** — 5 người có tài khoản riêng, mỗi người được giao gán một việc khác nhau. Đồng bộ đồng hồ và ghi mã 5 việc.
2. **Thực hiện** — Cả 5 người cùng làm trong 30 phút trên máy chủ chung. Mỗi người sửa và lưu nhiều lần, ghi giờ cùng mã bản máy chủ xác nhận.
3. **Đối chiếu** — Ghi dấu nhãn riêng cho từng việc, so sau 30 phút và khi mở lại.

**Đạt khi** — Đủ 5 người hoạt động đồng thời trong 30 phút, không lỗi. Cả 5 việc mở lại khớp bản cuối đã xác nhận, không thiếu, trùng hoặc lẫn nhãn giữa các việc.

## Chức năng mở rộng

<a id="tc-21"></a>

### TC-21 · FR-10 · Mức B

1. **Chuẩn bị** — Việc đã trả có lỗi tại frame 42.
2. **Thực hiện** — Mở task bị trả về từ danh sách.
3. **Đối chiếu** — Đếm từ danh sách tới đúng vật và camera.

**Đạt khi** — Việc bị trả nằm đầu danh sách. Tới đúng vị trí lỗi sau tối đa 2 lần bấm.

<a id="tc-22"></a>

### TC-22 · FR-11 · Mức B

1. **Chuẩn bị** — Dự án thử riêng có 20 việc chưa từng qua vòng 2. Dùng tài khoản vừa là Lead vừa là quản lý dự án.
2. **Thực hiện** — Chọn đủ 20 việc, đặt tỷ lệ 50%, ghi lý do rồi bốc một lần. Bài tự động là `kiem_tra_lay_mau.py`.
3. **Đối chiếu** — Kiểm tra mã việc được chọn, lý do và lịch sử của 10 việc còn lại. Chặn ca khi chưa duyệt quy tắc lấy mẫu.

**Đạt khi** — Khi có phê duyệt, đúng 10/20 việc vào vòng 2 theo danh sách đã chốt, 10 việc còn lại xử lý đúng quy tắc thử. Dự án thường vẫn duyệt 100% qua hai vòng.

<a id="tc-23"></a>

### TC-23 · FR-14 · Mức A

1. **Chuẩn bị** — Mẫu có mã track, mask và hộp 3D.
2. **Thực hiện** — Xuất COCO, KITTI rồi nhập lại.
3. **Đối chiếu** — So phần biểu diễn được theo từng định dạng và danh sách mất trường.

**Đạt khi** — Hình học khớp trong phạm vi biểu diễn của định dạng đích. Báo đúng phần mất như độ nghiêng, mã vật hoặc dấu xóa. Tệp xuất theo khung không có hộp ở khung bị loại.

<a id="tc-24"></a>

### TC-24 · FR-18 · Mức A

1. **Chuẩn bị** — Khung có hiệu chuẩn cùng nhãn chiếu. Ghi rõ hệ ảnh, phiên bản hiệu chuẩn, thời điểm LiDAR và camera.
2. **Thực hiện** — Chiếu nhãn 3D của Waymo, so với nhãn chiếu cùng hệ ảnh. Thử riêng hộp vẽ tay ở mục 10 với độ lệch thời gian ±50 ms và trường hợp không đủ vận tốc.
3. **Đối chiếu** — Lấy cạnh lệch nhất mỗi hộp, tính cả trung vị và p95.

**Đạt khi** — Trung vị không quá 1 pixel, p95 không quá 5 pixel trên mẫu Waymo. Ví dụ 10 m/s cho dịch chuyển đúng dấu ±0,5 m. Thiếu vận tốc phải hiện cảnh báo.

<a id="tc-25"></a>

### TC-25 · FR-19 · Mức A

1. **Chuẩn bị** — Tập sạch và bản sao cài lỗi có vị trí đã biết.
2. **Thực hiện** — Cài 1.000 lỗi mỗi loại vào nhãn gốc.
3. **Đối chiếu** — Đối chiếu cảnh báo với bảng lỗi theo từng loại và tập đối chứng.

**Đạt khi** — Phát hiện 1.000/1.000 lỗi ở từng loại. Số hộp sạch bị cảnh báo sai chia tổng số hộp sạch không quá 1%. Mỗi hộp chỉ đếm một lần trong tỷ lệ chung.

<a id="tc-26"></a>

### TC-26 · FR-22 · Mức A

1. **Chuẩn bị** — Có nháp đã lưu cục bộ, khóa còn hiệu lực.
2. **Thực hiện** — Ngắt mạng 60 giây, chỉnh hai nhãn rồi đóng tab. Nối mạng, mở lại bằng đúng tài khoản, xác minh khóa trước khi đồng bộ. Làm lại trên bản sao với một lệnh đã ghi nhưng mất phản hồi.
3. **Đối chiếu** — Đếm thao tác, thứ tự, phiên bản và sự kiện. Thử thêm nhánh nhiệm vụ bị sửa ở phiên khác khi mất mạng.

**Đạt khi** — Đọc lại đúng cả hai thay đổi theo thứ tự. Gửi lại cùng client_op sau mất phản hồi chỉ có một sự kiện. Khi phiên bản đã đổi, giữ bản nháp chờ đối chiếu và không tự ghi đè.

<a id="tc-27"></a>

### TC-27 · FR-23 · Mức A

1. **Chuẩn bị** — Chốt trước 25 xe có hộp chuẩn và từ 100 điểm trên các đoạn chưa dùng ở Phase 1. Không dùng bộ này để chỉnh thuật toán.
2. **Thực hiện** — Chạy AIBox trong pc-tool trên 25 mẫu xe có từ 100 điểm. Ghi vùng kéo, phiên bản thuật toán và kết quả trước khi sửa tay. Đo riêng mẫu ít điểm.
3. **Đối chiếu** — Tính diện tích giao chia hợp của hình chiếu mặt bằng cho mỗi xe.

**Đạt khi** — Độ khớp trung vị nhìn từ trên xuống từ 0,80.

<a id="tc-28"></a>

### TC-28 · FR-24 · Mức A

1. **Chuẩn bị** — Track giữ lại hai đầu và đáp án ở giữa.
2. **Thực hiện** — Dựng bản thử chỉ giữ các mốc cách nhau một giây, giữ đáp án trong tệp độc lập. Không dùng Delete vì sẽ tạo dấu loại. Bật nội suy và so lại.
3. **Đối chiếu** — So tâm theo mét trên đúng khung bị ẩn, ghi mẫu bị bỏ qua.

**Đạt khi** — Trong các khung đủ điều kiện đã chốt trước khi đo, tối đa 5% hộp lệch tâm trên 20 cm. Thiếu hộp dự kiến tính là sai. Không tính hai mốc nguồn vào mẫu số.

<a id="tc-29"></a>

### TC-29 · FR-14, FR-24, FR-38 · Mức A

1. **Chuẩn bị** — Hai track gồm đổi hướng và rời cảnh.
2. **Thực hiện** — Hướng đi từ 179° sang −179°. Vật ra khỏi cảnh giữa chừng.
3. **Đối chiếu** — Thêm mốc hiện lại ở 46 với cùng mã. Thử cả hộp ảnh và hộp 3D. Khung 42 bị che vẫn có hộp, 43–45 không có hộp, 46 hiện lại. Đo góc ở giữa hai mốc quay trên track 3D riêng.

**Đạt khi** — Góc đi qua ±180°. Không sinh hộp ở khung 43–45 và giữ đúng mã khi xuất hiện lại ở 46.

**Thử lại sau khi bật nội suy.** Với mốc 40 và 42 cách đều thời gian và không có dấu xóa, 41 có hộp nội suy (x=98 px trên ảnh). Xóa riêng 41, tính lại toàn track, chạy gợi ý theo lô và nhập lại gói. Khung 41 vẫn trống, có dấu loại và giữ nguyên mốc hai bên. Trong bản đối chứng, tạo mốc tay 41 rồi bỏ mốc bằng K. Khung 41 được tính lại vì không có dấu xóa. Làm lại, bấm K rồi kéo hộp trước khi lưu: 41 là mốc ở chỗ vừa kéo, hoàn tác và làm lại từng bước vẫn đúng. Thử thêm thời điểm lệch trong mục 09, x phải bằng 97 px. Chạy cả hai loại hộp.

Thử mốc giữa có hình học khác đường nội suy với các mốc 40, 42, 44. Ghi lại hình ở 41 và 43, xóa 42. Sau tính lại, 42 trống, 41 và 43 có hình như trước, hoàn tác khôi phục đúng tập mốc ban đầu. Đặt hai hướng tương đương q và −q ở hai đầu trong hệ xe đứng yên, khung giữa phải giữ nguyên độ nghiêng và không có giá trị vô định.

<a id="tc-30"></a>

### TC-30 · FR-25 · Mức A

1. **Chuẩn bị** — Track 100 khung có bản sao trước sửa.
2. **Thực hiện** — Đổi kích thước và lớp trên 100 khung đã chọn, hoàn tác. Lặp lại trên bản sao có khung đã xóa, mốc outside và khung ngoài vùng chọn.
3. **Đối chiếu** — So mọi kích thước trước thay đổi, sau thay đổi và sau hoàn tác.

Lớp thuộc về cả track, nên đổi lớp luôn áp dụng cho mọi khung và trang phải báo điều này trước khi đổi. Chỉ kích thước mới đổi được theo vùng chọn.

**Đạt khi** — Đổi đúng lớp và kích thước trên 100 khung ở lượt đầu. Lượt sau chỉ sửa phần hợp lệ trong vùng chọn, không sinh lại hộp đã xóa hoặc ngoài cảnh. Hoàn tác khôi phục cả dữ liệu và cờ.

<a id="tc-31"></a>

### TC-31 · FR-26 · Mức A

1. **Chuẩn bị** — Cố định dữ liệu, mô hình và tham số.
2. **Thực hiện** — Chạy tìm vật hai lần trên cùng đoạn frame. Xuất khi chưa nhận.
3. **Đối chiếu** — So danh sách gợi ý và tệp xuất trước khi người dùng xác nhận.

**Đạt khi** — Không có gợi ý trùng. Gợi ý chưa nhận không bị xuất.

<a id="tc-32"></a>

### TC-32 · FR-27 · Mức A

1. **Chuẩn bị** — 20 xe có cả ảnh và điểm từ các đoạn chưa dùng ở Phase 1. Khóa danh sách và đáp án trước khi chạy, tách khỏi tập chỉnh thuật toán.
2. **Thực hiện** — Chạy trên 20 xe mới. Nếu chạy bộ cũ để hồi quy thì báo riêng.
3. **Đối chiếu** — Dùng cùng quy ước độ khớp mặt bằng như TC-27, báo cả xe không sinh được hộp.

**Đạt khi** — Ít nhất 12 xe đạt độ khớp 0,70.

<a id="tc-33"></a>

### TC-33 · FR-28 · Mức B

1. **Chuẩn bị** — 50 vật trên máy đã ghi cấu hình.
2. **Thực hiện** — Bấm một lần trên mỗi vật và lưu thời gian đến khi mặt nạ tương ứng hiển thị.
3. **Đối chiếu** — Ghi riêng thời gian nạp mô hình trước khi cho bấm. Giữ đủ 50 lần bấm, kể cả lần đầu. Xếp tăng dần và đọc p95 ở vị trí 48.

**Đạt khi** — 50/50 lần bấm đều trả mặt nạ sau chưa đầy 1 giây. Báo p95, giá trị lớn nhất, số lỗi và số lần từ 1 giây trở lên.

<a id="tc-34"></a>

### TC-34 · FR-29 · Mức A

1. **Chuẩn bị** — Chuỗi có mặt nạ thủ công ở khung giữa.
2. **Thực hiện** — Lan mặt nạ về phía khung đã sửa tay. Chạy một đoạn khác có vật biến mất.
3. **Đối chiếu** — So từng pixel tại khung đã sửa, kể cả khi chạy lại.

**Đạt khi** — Giữ nguyên toàn bộ pixel đã sửa tay. Khi mất dấu thì dừng, không tiếp tục lan vào nền.

<a id="tc-35"></a>

### TC-35 · FR-30 · Mức B

1. **Chuẩn bị** — 20 xe có bộ điểm tham chiếu.
2. **Thực hiện** — Gợi ý nhãn điểm trên 20 xe.
3. **Đối chiếu** — Đối chiếu cụm với mã xe chuẩn. Đánh dấu cụm đối chứng trước khi thử. Một vài điểm rời trên đúng xe chưa đủ để tính là chọn đúng cụm. Báo cả số điểm chọn đúng chia tổng điểm thực của xe để tránh chọn vài điểm rồi kết luận đúng cả cụm.

**Đạt khi** — Ít nhất 17/20 xe đúng cụm. Với mỗi xe đạt, số điểm chọn đúng cá thể chia số điểm được chọn từ 95% trở lên. Tập chọn rỗng tính trượt. Báo thêm tỷ lệ điểm của xe bị bỏ sót.

<a id="tc-36"></a>

### TC-36 · FR-31 · Mức A

1. **Chuẩn bị** — Khung đã có hộp ảnh thủ công.
2. **Thực hiện** — Tạo box 2D nháp khi đã có box 2D sửa tay.
3. **Đối chiếu** — So từng cạnh và nguồn trước và sau nhận gợi ý.

**Đạt khi** — Box sửa tay không đổi.

<a id="tc-37"></a>

### TC-37 · FR-32 · Mức A

1. **Chuẩn bị** — Đoạn có quan hệ làn và cao độ đối chiếu.
2. **Thực hiện** — Nạp bản đồ một segment, so tim làn với mặt đường.
3. **Đối chiếu** — Ghi số làn đủ điểm và so tập cạnh, tránh chỉ so tổng.

**Đạt khi** — Trung vị độ lệch tuyệt đối theo chiều cao không quá 5 cm trên phần có đối chứng. Tập cạnh đúng mã và đúng chiều như nguồn. Thử thêm bắt dính và cảnh báo đầu mút gần chưa nối theo mục 15.

<a id="tc-38"></a>

### TC-38 · FR-33 · Mức B

1. **Chuẩn bị** — Có phím mặc định và trường nhập lý do.
2. **Thực hiện** — Đặt trùng phím. Gõ lý do issue có chữ trùng phím tắt.
3. **Đối chiếu** — Thử gán trùng, nhập ký tự, đổi phím hợp lệ và đăng nhập lại.

**Đạt khi** — Báo trùng. Không kích hoạt lệnh.

<a id="tc-39"></a>

### TC-39 · FR-34 · Mức B

1. **Chuẩn bị** — Ba nguồn có đo ở mục 16 là vẽ tay, AI và AI đã sửa. Mỗi nguồn có ba nhãn với thời gian thao tác đã biết. Ví dụ nhóm vẽ tay có 2, 6 và 4 giây. Thêm một việc hộp có mốc cách nhau để máy chủ nội suy, biết trước số hộp được tính.
2. **Thực hiện** — Tạo nhãn bằng ba cách, nghiệm thu rồi xem tab Working time. Với hộp nội suy, đọc `interpolated_boxes` ở `GET /tasks/{t}/box-mode`. Bài tự động là `kiem_tra_thoi_gian.py` cho ba nguồn và `kiem_tra_noi_suy.py` cho số hộp nội suy.
3. **Đối chiếu** — So sự kiện thô với báo cáo và tính lại thời lượng. Đếm riêng số hộp nội suy theo khung.

**Đạt khi** — Cả ba nguồn khớp sự kiện và trung vị tính độc lập. Số hộp nội suy khớp số đếm riêng và không có thời gian, vì do máy chủ tính. Nhóm vẽ tay có trung vị 4 giây. Không tính thời gian chờ hay tính hai lần khi gửi lại.

<a id="tc-40"></a>

### TC-40 · FR-35 · Mức B

1. **Chuẩn bị** — Vật nhìn thấy trên hai camera.
2. **Thực hiện** — Vào, ra chế độ tập trung. Ghim camera.
3. **Đối chiếu** — Ghim camera, đổi vật rồi thoát. So vị trí và mức zoom.

**Đạt khi** — Một lần bấm để vào và một lần để ra. Ẩn điểm xung quanh, chọn đồng bộ hai chiều ảnh và điểm, ưu tiên camera thấy rõ trước khi ghim. Camera đã ghim không đổi. Khi thoát, khôi phục góc nhìn và mức phóng.

<a id="tc-41"></a>

### TC-41 · FR-36 · Mức A

1. **Chuẩn bị** — Xe trên chuỗi dài hơn 10 khung.
2. **Thực hiện** — Chép xe đang chạy sang 10 frame kế.
3. **Đối chiếu** — Liệt kê cặp frame và ID sau khi chép lần hai.

**Đạt khi** — Giữ ID, lớp và kích thước. Vị trí nháp theo vận tốc và thời gian giữa hai khung. Chép lại không tạo hộp trùng hoặc ghi đè nhãn tay.

<a id="tc-42"></a>

### TC-42 · FR-37 · Mức B

1. **Chuẩn bị** — 20 xe có cao độ nền tham chiếu.
2. **Thực hiện** — Hạ đáy box ở 20 xe.
3. **Đối chiếu** — So từng đáy với nền tại xe, ghi các trường hợp dốc.

**Đạt khi** — Đáy cách mặt đường không quá 5 cm ở ít nhất 18/20 xe trước khi sửa tay. Kiểm tra thêm khả năng sửa ở dốc, lọc nền và đổi màu theo độ cao hoặc cường độ.

## Yêu cầu phi chức năng

<a id="tc-43"></a>

### TC-43 · NFR-01, NFR-02, NFR-10 · Mức A

1. **Chuẩn bị** — Cùng 50 khung cố định, có mẫu 160.000 điểm. Ghi rõ bộ nhớ đệm và cơ chế nạp trước.
2. **Thực hiện** — Mở và chuyển hết 50 khung, lặp 5 lượt trong mạng nội bộ. Đo riêng lúc mở đầu và 49 lần chuyển có nạp trước mỗi lượt. Ghi số điểm cùng số byte PCD binary_compressed kèm header, thời gian giải nén và kết quả so thứ tự chỉ số gốc ở TC-16.
3. **Đối chiếu** — Đo tách lần mở đầu và chuyển khung, lưu byte truyền thực.

**Đạt khi** — Mở không quá 3 giây. Lật không quá 0,5 giây (trung vị). Mỗi đám mây 160.000 điểm đã nén không quá 800.000 byte (0,8 MB). Ghi riêng tiêu đề mạng, ảnh và dữ liệu khác.

<a id="tc-44"></a>

### TC-44 · NFR-03 · Mức A

1. **Chuẩn bị** — Máy yếu nhất, cùng kích thước cửa sổ.
2. **Thực hiện** — Xoay point cloud 160 nghìn điểm trong 30 giây.
3. **Đối chiếu** — Đếm khung thực tế đã vẽ trong 30 giây, loại thời gian tải ban đầu.

**Đạt khi** — Trung bình từ 30 hình/giây trên máy yếu nhất của nhóm, tương ứng ít nhất 900 hình trong 30 giây.

<a id="tc-45"></a>

### TC-45 · NFR-04, NFR-09 · Mức A

1. **Chuẩn bị** — Máy thử được phép, tài khoản và việc riêng cho từng phiên. Chốt cấu hình, thời gian làm nóng, tần suất lưu và thời lượng thử tải trước khi chạy.
2. **Thực hiện** — Đo 5 người thật lưu liên tục trong 10 phút. Chạy riêng 10, 50 rồi 100 phiên độc lập. Mỗi phiên lưu 10 giây/lần, đổi khung 5 giây/lần. Chạy 3 lượt mỗi mức, mỗi lượt 10 phút sau làm nóng. Sau đó thử đỉnh 100 phiên, vẫn lưu 10 giây/lần và chuyển khung mỗi giây, báo riêng.
3. **Đối chiếu** — Tách hai nhóm người thật và giả lập. Tính p95 trên từng lượt, ghi lỗi riêng.

**Đạt khi** — Lượt 5 người thật và từng lượt 100 phiên chuẩn có p95 lưu dưới 500 ms, 0 lỗi và đọc lại đúng. Mỗi lượt 100 phiên chuẩn đủ 6.000 lần lưu và 12.000 lần chuyển khung. Tách kết quả đỉnh khỏi điều kiện đạt.

<a id="tc-46"></a>

### TC-46 · NFR-05 · Mức A

1. **Chuẩn bị** — Môi trường phục hồi cách ly, bản sao đã kiểm tra.
2. **Thực hiện** — Khôi phục từ bản sao lưu trên máy trống cách ly.
3. **Đối chiếu** — Mô phỏng mất máy bằng một máy thử trống, không xóa máy đang dùng. So nhãn, quyền và lịch sử.

**Đạt khi** — Khôi phục trong tối đa 1 giờ và mất tối đa 24 giờ cập nhật theo NFR-05. Mọi nhãn, quyền, sự kiện có tại mốc sao lưu còn nguyên.

**Thử thêm khi khôi phục không trọn.** Máy đích chỉ cài lại MySQL mà kho còn tệp cũ thì lệnh phải từ chối. Khôi phục lỗi hoặc bị ngắt trước khi thay xong thì dữ liệu máy đích còn nguyên.

<a id="tc-47"></a>

### TC-47 · NFR-06 · Mức A

1. **Chuẩn bị** — Cấu hình cổng và quy tắc truy cập máy nhóm.
2. **Thực hiện** — Rà cổng, chính sách bucket và proxy. Dùng tệp thử, so lần tải hợp lệ với lần mở ẩn danh và mở lại từ phiên đã thu hồi quyền. Xác nhận đăng ký bị tắt và vai thường không thể xóa tài khoản giả theo TC-02.
3. **Đối chiếu** — Đối chiếu danh sách dịch vụ công bố và cấu hình mạng với chính sách mạng riêng.

**Đạt khi** — Không có dịch vụ VAM nào công khai ra Internet trên máy nhóm. Người có quyền vẫn kết nối qua mạng riêng. Ẩn danh và người đã bị thu hồi quyền không tải được tệp qua đường gốc hoặc VAM. Không có tài khoản mới hay tài khoản bị xóa trái quyền.

<a id="tc-48"></a>

### TC-48 · NFR-07 · Mức A

1. **Chuẩn bị** — Danh sách thư viện trực tiếp và gián tiếp theo phiên bản.
2. **Thực hiện** — Rà mã, phụ thuộc trong image, driver JDBC, phần lấy từ CVAT và dịch vụ. Đối chiếu phiên bản thực chạy, thông báo bản quyền và biên bản duyệt.
3. **Đối chiếu** — Đối chiếu từng giấy phép với danh sách NFR-07, ghi riêng mục chưa rõ.

**Đạt khi** — Đủ bằng chứng cho các thành phần theo NFR-07 và D-05. Chỉ MySQL và MinIO nguyên bản chạy riêng trong PoC được hưởng ngoại lệ hạ tầng. Connector/J và mã tích hợp phải được rà riêng. Thiếu căn cứ ghi “Bị chặn”, vi phạm chưa được duyệt ghi “Không đạt”.

<a id="tc-49"></a>

### TC-49 · NFR-08 · Mức A

1. **Chuẩn bị** — Gói xuất có đủ nguồn và nhật ký.
2. **Thực hiện** — Chọn ngẫu nhiên 20 nhãn đã xuất.
3. **Đối chiếu** — Chọn 20 mã và đối chiếu người, nguồn, thời điểm và phiên bản theo sự kiện.

**Đạt khi** — 20/20 nhãn truy được người tạo, nguồn, thời điểm và phiên bản khớp lịch sử. Báo rõ kích thước mẫu khi kết luận.
