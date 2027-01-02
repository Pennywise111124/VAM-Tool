# 03 · Đặc tả chức năng và truy vết yêu cầu

[Mục lục](../README.md)

Mở từ một mã yêu cầu để tìm người thao tác, đầu vào, kết quả và bài kiểm tra. Bảng dưới dùng mã gốc để nhóm đang làm việc không phải đổi tên. FR-16 chia thành năm loại. FR-17 là yêu cầu tổng hợp, đánh giá qua từng chức năng con.

## Luồng chuẩn và phản hồi lỗi

| Người và thao tác | Dữ liệu tối thiểu | Kết quả, ngoại lệ và cách tiếp tục |
|---|---|---|
| Lead tạo dự án, quản lý thêm người | Tên, danh mục lớp, thành viên, vai | Trả mã dự án. Vai sai hoặc trùng bộ dự án, thành viên và vai thì giữ biểu mẫu và chỉ rõ dòng lỗi |
| Quản lý nạp đoạn | Mã tệp đã đăng ký, phiên bản định dạng | Trả mã tiến trình. Thiếu camera báo theo khung, thiếu hiệu chuẩn chặn phép chiếu phụ thuộc |
| Quản lý chia việc | Loại nhãn, khoảng khung, ba người | Hiện số việc và người nhận. Chặn khoảng vượt đoạn và giao trùng vai |
| Người gán mở, sửa, lưu | Mã việc, phiên bản, thao tác | Hiện bản mới khi máy chủ xác nhận. Xung đột giữ bản nháp để so với bản hiện hành |
| Người duyệt trả bài | Vị trí, mô tả, vòng | Mở lại đúng vị trí cho người gán. Thiếu lý do thì giữ bản đang duyệt |
| Quản lý xuất, nhập thử | Bản nghiệm thu và dự án trống | Trả báo cáo chênh lệch. Sai tệp hoặc thiếu quan hệ thì không công bố dữ liệu nhập |

## Tra cứu yêu cầu

Cột **Tuần** của FR là mốc kiểm thử dự kiến, số 1 ứng với v0.5, số 2 ứng với v1.0. Cột căn cứ của NFR giải thích cách chọn ngưỡng. Đây là tiêu chí thiết kế. Ghi kết quả thử vào [phiếu nghiệm thu](../09_QA/Mau_nghiem_thu.csv) theo hướng dẫn ở [mục 22](../09_QA/22_Test_cases.md).

| Mã | Hành vi hoặc thuộc tính | Tiêu chí | Tuần | Kiểm tra |
|---|---|---|---|---|
| FR-01 | Mỗi người dùng tài khoản riêng để đăng nhập và đăng xuất | Sai mật khẩu thì không vào được. Đăng xuất xong bấm Back không xem lại được dữ liệu | 1 | [TC-01](../09_QA/22_Test_cases.md#tc-01) |
| FR-02 | Server kiểm tra quyền ở mọi yêu cầu, mặc định từ chối | API của nhiệm vụ trả 403 nếu vai trò và phân công không cho phép thao tác | 1 | [TC-02](../09_QA/22_Test_cases.md#tc-02) |
| FR-03 | Mật khẩu lưu dạng băm. Phiên hết hạn không dùng lại được | Trong cơ sở dữ liệu không có mật khẩu gốc | 1 | [TC-01](../09_QA/22_Test_cases.md#tc-01) |
| FR-04 | Vai trò gán theo từng project | Cùng một người là Annotator ở project A và Reviewer ở project B | 1 | [TC-02](../09_QA/22_Test_cases.md#tc-02) |
| FR-05 | Giao task cho Annotator, Reviewer 1, Reviewer 2 | Chọn trùng người thì bị từ chối kèm lý do | 1 | [TC-03](../09_QA/22_Test_cases.md#tc-03), [TC-09](../09_QA/22_Test_cases.md#tc-09) |
| FR-06 | Tự chuyển bước và chuyển người khi nộp, duyệt, trả về | Không ai phải chuyển tay. 20/20 công việc chuyển đúng ở mọi lượt | 1 | [TC-04](../09_QA/22_Test_cases.md#tc-04), [TC-09](../09_QA/22_Test_cases.md#tc-09) |
| FR-07 | Góp ý gắn với nhãn hoặc vị trí thiếu vật. Lỗi mở được trả lời, sau đó người duyệt đóng hoặc mở lại | Annotator không đóng được issue. Chỉ vòng tạo ra issue được đóng | 1 | [TC-05](../09_QA/22_Test_cases.md#tc-05), [TC-06](../09_QA/22_Test_cases.md#tc-06) |
| FR-08 | Khóa nhãn khi đã nghiệm thu. Chỉ Manager mở lại, có lý do | Không vai nào sửa được, kể cả gọi thẳng API. Bản cũ vẫn còn | 1 | [TC-07](../09_QA/22_Test_cases.md#tc-07), [TC-08](../09_QA/22_Test_cases.md#tc-08) |
| FR-09 | Lưu lịch sử: ai, làm gì, lúc nào, lý do | Dựng lại được toàn bộ đường đi của một task | 1 | [TC-08](../09_QA/22_Test_cases.md#tc-08) |
| FR-10 | Task bị trả về nằm đầu danh sách, mở thẳng tới chỗ có issue | Từ danh sách tới nhãn bị lỗi không quá 2 lần bấm | 2 | [TC-21](../09_QA/22_Test_cases.md#tc-21) |
| FR-11 | Thử chọn mẫu cho vòng 2 trong dự án riêng | Mặc định 100%. Chỉ thử 50% sau khi xác nhận cách xử lý phần không được chọn | 2 | [TC-22](../09_QA/22_Test_cases.md#tc-22) |
| FR-12 | Nạp segment: ảnh, point cloud, calibration, ego-pose, bản đồ | Báo rõ phần nào thiếu. Đủ số frame so với file gốc | 1 | [TC-10](../09_QA/22_Test_cases.md#tc-10) |
| FR-13 | Truy được mã vật, thời điểm và hệ tọa độ theo loại nhãn | Track có ID ổn định. Tra thời gian qua khung và cảm biến. Làn theo đoạn dùng hệ thế giới và mã làn | 1 | [TC-11](../09_QA/22_Test_cases.md#tc-11) |
| FR-14 | Ở chế độ gán tay chỉ hiện hộp tại mốc đã gán. Giữ nguyên dữ liệu khi xuất và nhập lại | JSON của VAM: 100% nhãn, track, khung chính, chế độ hiển thị, khung đã xóa riêng, cờ occluded và outside hợp lệ giữ nguyên. Cặp cùng đúng được chuẩn hóa khi nhập theo mục 09 (tuần 1). COCO, KITTI: báo rõ trường nào bị bỏ (tuần 2) | 1, 2 | [TC-12](../09_QA/22_Test_cases.md#tc-12), [TC-23](../09_QA/22_Test_cases.md#tc-23), [TC-29](../09_QA/22_Test_cases.md#tc-29) |
| FR-15 | Dữ liệu và nhãn lưu tập trung | Hai máy khác nhau thấy cùng một bản | 1 | [TC-11](../09_QA/22_Test_cases.md#tc-11) |
| FR-16a | Box 2D trên ảnh, có track | Phóng to, đổi cỡ cửa sổ rồi mở lại: tọa độ lệch dưới 0,5 pixel | 1 | [TC-13](../09_QA/22_Test_cases.md#tc-13) |
| FR-16b | Segmentation 2D: đa giác, cọ, tẩy | Lưu rồi mở lại: từng pixel giống hệt | 1 | [TC-14](../09_QA/22_Test_cases.md#tc-14) |
| FR-16c | Box 3D: vị trí, kích thước, hướng. Ba khung phụ. Track | Lưu rồi mở lại: lệch dưới 1 mm và 0,01° | 1 | [TC-15](../09_QA/22_Test_cases.md#tc-15) |
| FR-16d | Segmentation 3D: chọn điểm, gán lớp và cá thể | Giữ nguyên từng chỉ số điểm, lớp và mã cá thể | 1 | [TC-16](../09_QA/22_Test_cases.md#tc-16) |
| FR-16e | HDMap: vẽ, sửa làn và vạch. Nối làn trước, làn sau | Quan hệ giữa các làn giữ nguyên sau khi lưu | 1 | [TC-17](../09_QA/22_Test_cases.md#tc-17) |
| FR-17 | Yêu cầu chung của Phase 1, tách thành FR-23 đến FR-33 và FR-35 đến FR-38 | Các yêu cầu con đạt | 2 | Tổng hợp 15 yêu cầu con, không cộng thêm ca vào mẫu số |
| FR-18 | Hiện box 3D trên ảnh camera, cập nhật khi đang kéo | Lệch trung vị không quá 1 pixel, p95 không quá 5 pixel so với nhãn chiếu của Waymo | 2 | [TC-24](../09_QA/22_Test_cases.md#tc-24) |
| FR-23 | Kéo một vùng quanh xe, box 3D tự căn | Trên 25 mẫu xe mới theo TC-27, độ khớp trung vị nhìn từ trên xuống từ 0,80 | 2 | [TC-27](../09_QA/22_Test_cases.md#tc-27) |
| FR-24 | Có thể nội suy hộp ảnh cùng camera và hộp 3D theo tâm và quaternion trong hệ thế giới | Với 3D ở 1 mốc/giây, tối đa 5% hộp lệch tâm trên 20 cm. Với ảnh, khung 41 có x=98 px trong mẫu thời gian cách đều | 2 | [TC-28](../09_QA/22_Test_cases.md#tc-28), [TC-29](../09_QA/22_Test_cases.md#tc-29) |
| FR-25 | Sửa kích thước, lớp cho cả track. Xem và sửa một track trên nhiều frame | Đổi kích thước mọi hộp thuộc phạm vi đã xác nhận. Không tạo lại hộp bị xóa hoặc ngoài cảnh | 2 | [TC-30](../09_QA/22_Test_cases.md#tc-30) |
| FR-26 | AI tìm vật trên ảnh. Người dùng nhận, sửa hoặc bỏ | Gợi ý chưa nhận thì không nằm trong file xuất | 2 | [TC-31](../09_QA/22_Test_cases.md#tc-31) |
| FR-27 | Từ khung 2D tạo box 3D nháp | Trên 20 xe mới theo TC-32, ít nhất 12 xe đạt độ khớp 0,70 | 2 | [TC-32](../09_QA/22_Test_cases.md#tc-32) |
| FR-28 | Khoanh vùng ảnh bằng vài lần bấm (SAM) | Mục tiêu mỗi lần bấm dưới 1 giây. Chấm trên cả 50 lần, báo thêm p95 | 2 | [TC-33](../09_QA/22_Test_cases.md#tc-33) |
| FR-29 | Lan mask 2D sang các frame kế tiếp | Dừng khi mất dấu. Không ghi đè nhãn sửa tay | 2 | [TC-34](../09_QA/22_Test_cases.md#tc-34) |
| FR-30 | Gợi ý nhãn điểm từ box 3D hoặc khung 2D | Ít nhất 17/20 xe chọn đúng cụm, mỗi cụm đạt từ 95% điểm đúng theo TC-35 | 2 | [TC-35](../09_QA/22_Test_cases.md#tc-35) |
| FR-31 | Tạo box 2D nháp từ box 3D | Không ghi đè box 2D đã sửa tay | 2 | [TC-36](../09_QA/22_Test_cases.md#tc-36) |
| FR-32 | Nạp bản đồ Waymo, bắt dính điểm, kiểm tra làn chưa nối | Tim làn lệch mặt đường trung vị không quá 5 cm | 2 | [TC-37](../09_QA/22_Test_cases.md#tc-37) |
| FR-33 | Phím tắt tùy chỉnh | Báo khi trùng phím. Không chạy khi đang gõ chữ | 2 | [TC-38](../09_QA/22_Test_cases.md#tc-38) |
| FR-35 | Chế độ tập trung: chọn một vật thì ẩn điểm xung quanh, tự đưa camera thấy rõ nhất lên trước, chọn ở ảnh hay ở point cloud đều sáng cả hai bên | Một lần bấm để vào và ra. Ghim được camera. Thoát ra thì góc nhìn cũ trở lại | 2 | [TC-40](../09_QA/22_Test_cases.md#tc-40) |
| FR-36 | Chép vật sang frame kế, đặt sẵn vị trí theo vận tốc của vật | Giữ ID, lớp, kích thước. Không tạo hai box cho cùng một xe | 2 | [TC-41](../09_QA/22_Test_cases.md#tc-41) |
| FR-37 | Lọc mặt đường, tô màu theo độ cao hoặc cường độ, tự hạ đáy box xuống mặt đường | Ít nhất 18/20 xe có đáy hộp cách nền không quá 5 cm theo TC-42. Sửa tay được khi xe ở dốc | 2 | [TC-42](../09_QA/22_Test_cases.md#tc-42) |
| FR-38 | Đánh dấu vật bị che và vật đã ra khỏi cảnh | Bị che vẫn giữ hộp. Dừng từ mốc outside đến mốc hiện lại. Lưu và đọc cờ ở v0.5, hoàn thiện thao tác và nội suy | 1, 2 | [TC-12](../09_QA/22_Test_cases.md#tc-12), [TC-29](../09_QA/22_Test_cases.md#tc-29) |
| FR-19 | QC tự động: kích thước 3D, hướng, ID | Bắt được 100% lỗi thô cài sẵn, báo nhầm không quá 1% số box | 2 | [TC-25](../09_QA/22_Test_cases.md#tc-25) |
| FR-20 | Nhiều người truy cập từ xa, làm cùng lúc | 5 người làm 5 task khác nhau trong 30 phút không lỗi | 1 | [TC-19](../09_QA/22_Test_cases.md#tc-19), [TC-20](../09_QA/22_Test_cases.md#tc-20) |
| FR-21 | Chỉ phiên đang giữ khóa hợp lệ được ghi đúng phiên bản | Khóa cũ trả 423. Khóa hợp lệ nhưng phiên bản cũ trả 409. Mỗi ca đạt 20/20 lượt, giữ nguyên dữ liệu khi bị từ chối | 1 | [TC-18A](../09_QA/22_Test_cases.md#tc-18a), [TC-18B](../09_QA/22_Test_cases.md#tc-18b), [TC-19](../09_QA/22_Test_cases.md#tc-19) |
| FR-22 | Tự lưu. Mất mạng không mất phần đang làm | Ngắt mạng 1 phút rồi nối lại: không mất thao tác nào | 2 | [TC-26](../09_QA/22_Test_cases.md#tc-26) |
| FR-34 | Ghi nguồn của nhãn (tay, nội suy, AI, AI đã sửa) và thời gian thao tác | Xem được thời gian trung vị mỗi nhãn vẽ tay, AI và AI đã sửa. Hộp nội suy chỉ đếm số lượng | 2 | [TC-39](../09_QA/22_Test_cases.md#tc-39) |

| Mã | Hành vi hoặc thuộc tính | Tiêu chí | Căn cứ ban đầu | Kiểm tra |
|---|---|---|---|---|
| NFR-01 | Mở khung 3D đầu tiên | Không quá 3 giây trong mạng nội bộ | E15 đo 620 ms trên Xtreme1 với cache, chưa đo bản VAM | [TC-43](../09_QA/22_Test_cases.md#tc-43) |
| NFR-02 | Chuyển sang frame kế | Trung vị không quá 0,5 giây khi đã nạp trước | Người gán lật frame liên tục | [TC-43](../09_QA/22_Test_cases.md#tc-43) |
| NFR-03 | Độ mượt khi xoay point cloud 160 nghìn điểm | Từ 30 hình/giây | Một frame Waymo có khoảng chừng đó điểm | [TC-44](../09_QA/22_Test_cases.md#tc-44) |
| NFR-04 | Lưu một thay đổi | Dưới 0,5 giây (p95) | Tự lưu không được làm gián đoạn | [TC-45](../09_QA/22_Test_cases.md#tc-45) |
| NFR-05 | An toàn dữ liệu | Mất tối đa 24 giờ dữ liệu khi hỏng ổ đĩa | Sao lưu mỗi ngày | [TC-46](../09_QA/22_Test_cases.md#tc-46) |
| NFR-06 | Bảo mật | Không có đường vào từ Internet công khai khi chạy trên máy nhóm | Dữ liệu Waymo không được phát tán | [TC-47](../09_QA/22_Test_cases.md#tc-47) |
| NFR-07 | Giấy phép | Mã nhóm và thư viện đóng gói dùng MIT, Apache 2.0, BSD hoặc có duyệt riêng. Chỉ hai dịch vụ nguyên bản MySQL và MinIO thuộc ngoại lệ D-05 trong PoC nội bộ | Kiểm tra driver và phụ thuộc trực tiếp, gián tiếp theo mục 20 | [TC-48](../09_QA/22_Test_cases.md#tc-48) |
| NFR-08 | Truy vết | Mọi nhãn trả lời được: ai tạo, từ đâu, phiên bản nào | Yêu cầu của quy trình duyệt | [TC-49](../09_QA/22_Test_cases.md#tc-49) |
| NFR-09 | Tải 100 phiên độc lập | Mỗi phiên lưu 10 giây/lần và đổi khung 5 giây/lần. p95 lưu dưới 500 ms, 0 lỗi, đọc lại đúng | Mức đỉnh đổi khung mỗi giây báo riêng | [TC-45](../09_QA/22_Test_cases.md#tc-45) |
| NFR-10 | Truyền đám mây điểm | Thử PCD binary_compressed theo mục 14. Tối đa 800.000 byte mỗi khung 160.000 điểm, giữ thứ tự gốc | Dự toán 128 Mbps ở mức chuẩn và 640 Mbps ở mức đỉnh, chỉ tính dữ liệu điểm | [TC-43](../09_QA/22_Test_cases.md#tc-43) |

<a id="hien-trang"></a>

## Hiện trạng ngày 02/01/2027

Bảng này tổng hợp theo mã nguồn và minh chứng. “Đã có” nghĩa là chức năng chạy được, chưa có nghĩa ca thử chính thức đã đạt. Chỉ Lead cập nhật bảng, sau mỗi lần gộp. Các trang khác dẫn về đây, không chép lại.

| Nhóm | Đã có | Còn thiếu |
|---|---|---|
| Tài khoản và quy trình, FR-01 đến FR-10, FR-21 | Lead cấp tài khoản, đổi mật khẩu tạm ở lần đăng nhập đầu, vai theo dự án, giao việc, hạn, ưu tiên, tiến độ, hủy và khôi phục việc, hai vòng duyệt khác người, góp ý, trả bài mở thẳng chỗ lỗi, nghiệm thu, mở lại, khóa sửa và kiểm tra phiên bản | So hai bản khi xung đột |
| Dữ liệu, FR-12 đến FR-15 | Ba đoạn Waymo, năm camera. Gói VAM cho hộp 2D, mặt nạ, hộp 3D, xuất và nhập ngay trên trang dự án. Mở trình vẽ thẳng từ trang Datasets | Nhập nhãn có sẵn của Waymo. Gói cho điểm và làn. COCO, KITTI. Bản đồ |
| Ảnh, FR-16a, FR-16b | Hộp, đa giác, đường, điểm, elip, thẻ khung, cọ, tẩy, bắt điểm, giảm đỉnh, lỗ, cắt, nối | Nội suy cho hình khác hộp và cho mặt nạ |
| Hộp 3D, FR-16c, FR-23, FR-24, FR-38 | Kéo vùng tự căn, ba góc nhìn, track, mốc, nội suy trong hệ thế giới, bị che, ra khỏi cảnh, gộp, tách | Đo lại FR-23, FR-24 trên bản VAM |
| Điểm và làn, FR-16d, FR-16e, FR-30, FR-32 | Lớp, mã số lớp, trang tạo việc. Việc mở được ở trang 3D để xem | Lưu, trình vẽ, duyệt, xuất |
| Chiếu và camera, FR-18, FR-31, FR-35 | Hiện hộp 3D trên ảnh theo mô hình lỗ kim | Bù chuyển động, hộp 2D nháp, chế độ tập trung |
| Thao tác theo track, FR-25, FR-36 | Track có ở mọi khung từ mốc đầu tới khi đánh dấu Outside | Đổi kích thước cả track, xem nhiều khung, chọn nhiều vật |
| AI, FR-26, FR-28, FR-29 | Đường nối thử ngoài việc VAM, mô hình ảnh nhỏ chạy trên CPU | Nháp trong việc VAM, SAM, lan mặt nạ |
| QC và số đo, FR-19, FR-34 | QC cho hộp 2D và 3D, bắt ghi lý do khi nộp còn cảnh báo. Trang vẽ ảnh, mặt nạ và hộp 3D gửi thời gian thao tác, quản lý xem trung vị theo nguồn ở tab Working time | Thời gian duyệt |
| Lưu và phím, FR-22, FR-33 | Tự lưu khi chuyển khung và mỗi phút một lần, kể cả mặt nạ, gửi lại an toàn khi mất phản hồi, chuyển sang chỉ xem khi có người lưu xen | Nháp khi mất mạng, đổi phím |
| Giao diện chung | Một bộ màu đủ tương phản, menu, danh sách và nút dùng được bằng bàn phím, quy ước ở [mục 12](../04_Frontend_2D/12_UI_UX.md) | Vài nút nhỏ chưa dùng được bằng phím, chưa thử Firefox, Safari và trình đọc màn hình |
| Vận hành, NFR | Giới hạn mạng, máy chung. Sao lưu và khôi phục, so khớp xong mới thay dữ liệu máy đích, đã thử 89/89. 5 phiên giả lập trong 30 phút, 2.982 lần lưu không lỗi, p95 44 ms | 5 người thật cùng lúc, tải 100 phiên, khôi phục với kho lớn |

Các điểm của yêu cầu còn chờ quyết định nằm ở [mục 01](01_Yeu_cau.md#cho-chot).

## Danh sách ý tưởng

Danh sách gồm 36 ý tưởng ban đầu, 13 ý tưởng nhóm G và 10 chức năng nhóm H thấy thiếu khi so với CVAT, Xtreme1 và các công cụ khác. Lead chốt ngày 31/12/2026: làm tất cả. Ý tưởng không có mã FR hoặc TC thì người làm viết bài thử trong cùng PR. Chữ cái đầu của mã ý tưởng chỉ nhóm chức năng, không phải khu A–F ở [mục 18](../00_Dung_chung/18_Quy_uoc.md#khu).

| Mã | Ý tưởng | Tình trạng |
|---|---|---|
| A1 | Kéo hoặc bấm một lần, box tự khớp vật | Đã có, FR-23 |
| A2 | Siết box sát điểm sau khi đặt tay | Đã có, FR-23 |
| A3 | Hạ box xuống mặt đường | Chưa có, FR-37 |
| A4 | Tự xoay đầu xe theo hướng chạy | Chưa có |
| A5 | Vật đứng yên: đặt một box, dùng cho mọi frame | Đã có một phần: sau mốc cuối hộp đứng yên trong hệ thế giới. Còn thiếu các khung trước mốc đầu và nút đánh dấu |
| A6 | Gộp point cloud của nhiều frame | Chưa có, đo thêm độ mượt |
| A7 | Khóa kích thước cho cả track | Chưa có, FR-25 |
| A8 | Xem và sửa một vật trên nhiều frame cùng lúc | Chưa có, FR-25 |
| A9 | Nội suy giữa các frame chính | Đã có, FR-24 |
| A10 | Chép vật sang frame kế, đặt sẵn theo vận tốc | Chưa có, FR-36 |
| A11 | Tự theo dõi vật qua nhiều frame | Chưa có, làm cả trên ảnh và trong đám mây điểm |
| A12 | Tự bỏ frame chính thừa | Chưa có |
| A13 | Gộp, tách track | Đã có |
| B1 | Chiếu box 3D lên ảnh | FR-18. Đã có bản chưa bù chuyển động |
| B2 | Từ khung 2D tạo box 3D | Chưa có, FR-27 |
| B3 | Từ box 3D tạo box 2D nháp trên mọi camera | Chưa có, FR-31 |
| B4 | Tự chuyển sang camera thấy rõ vật nhất | Chưa có, FR-35 |
| C1 | Bấm vài điểm, AI khoanh vùng | Chưa có, FR-28, SAM 2.1 |
| C2 | AI tìm vật, người nhận hoặc bỏ | Chưa có, FR-26 |
| C3 | Lan mask sang frame kế | Chưa có, FR-29 |
| C4 | Vẽ một mẫu, AI tìm các vật giống | Chưa có, SAM 3 |
| D1 | Khoanh vùng hoặc quét cọ để chọn điểm | Chưa có, FR-16d |
| D2 | Lấy mọi điểm trong box 3D | Chưa có, FR-16d và FR-30 |
| D3 | Tách mặt đường tự động | Chưa có, FR-37 |
| D4 | Ẩn hoặc khóa điểm đã gán | Chưa có, FR-16d |
| D5 | Lọc điểm theo độ cao, cường độ | FR-37. Đã có tô màu, chưa có lọc |
| E1 | Vẽ làn trên nền point cloud | Chưa có, FR-16e |
| E2 | Bắt dính đỉnh, tách và nối đường | Chưa có, FR-32 |
| E3 | Kiểm tra làn chưa nối | Chưa có, FR-32 |
| F1 | Chế độ tập trung: ẩn điểm quanh vật đang sửa | Chưa có, FR-35 |
| F2 | Phím tắt người dùng tự đổi | Chưa có, FR-33 |
| F3 | QC tự động, mở thẳng tới lỗi | Có cho hộp 2D và 3D, luật đã đo trên ba đoạn Waymo, đã qua bài thử máy chủ, FR-19 |
| F4 | Tô màu nhãn theo trạng thái duyệt | Chưa có |
| F5 | Đánh dấu vật bị che, vật đã ra khỏi cảnh | Đã có, FR-38 |
| F6 | Thước đo khoảng cách | Chưa có |
| F7 | Chọn cảnh khó để gán trước | Chưa có |
| G1 | Chọn nhiều vật, đổi lớp, thuộc tính, xóa một lần | Chưa có |
| G2 | Vẽ hộp 2D bằng bốn điểm mép | Chưa có |
| G3 | Kích thước mặc định theo lớp khi vật có ít điểm | Chưa có |
| G4 | Bấm một cụm điểm để gán, sau khi tách mặt đường | Chưa có |
| G5 | Chép nhãn điểm của vật đứng yên sang khung khác qua hệ thế giới | Chưa có |
| G6 | Gợi ý vạch đường từ cường độ LiDAR | Chưa có, làm nháp |
| G7 | Vẽ đường song song với đường có sẵn | Chưa có |
| G8 | Lưới ảnh nhỏ theo lớp để soát sai lớp | Có cho hộp 2D và mặt nạ, phần tính đã qua bài thử |
| G9 | Lọc nhãn theo nguồn tạo | Đã có ở trang 2D, mặt nạ và 3D |
| G10 | Bàn phím chỉ để điền thuộc tính, tự nhảy vật kế | Chưa có |
| G11 | Tia nhìn từ một điểm trên ảnh sang đám mây điểm | Chưa có |
| G12 | Bảng tổng hợp lỗi hay gặp cho người gán | Chưa có |
| G13 | Tìm vật bằng câu chữ | Chưa có, SAM 3, cần duyệt giấy phép |
| H1 | Tìm hộp 3D trong đám mây điểm bằng mô hình đi kèm Xtreme1 | Chưa có |
| H2 | Nội suy đa giác và mặt nạ | Chưa có |
| H3 | Khung xương điểm nối | Chưa có |
| H4 | Xoay ảnh khi xem, bắt điểm vào giữa cạnh | Chưa có |
| H5 | Tag ở trang mặt nạ và 3D | Chưa có |
| H6 | Nối track của hai việc kề nhau | Có, đã qua bài thử máy chủ. Gợi ý theo vị trí, quản lý chọn, không sửa nhãn |
| H7 | Thuộc tính bắt buộc, đánh dấu khung hỏng | Chưa có |
| H8 | Hướng dẫn gán ngay trong trang vẽ | Chưa có |
| H9 | Nút nhập gói trên trang dự án | Đã có, kiểm tra trước khi ghi. Phần sửa nhãn sau khi nhập của TC-12 chưa thử trên giao diện |
| H10 | Buộc đổi mật khẩu lần đầu | Có từ V13, TC-01 |

## Quy tắc chấm và phạm vi thử nghiệm

- FR-17 là mục tổng hợp. Trong 52 dòng yêu cầu có 51 dòng đối chiếu trực tiếp với ca thử. Báo riêng tiến độ 15 yêu cầu con của FR-17, không tính lại thành một ca thứ 51.
- FR-28 yêu cầu từng lần bấm dưới 1 giây. TC-33 báo cả thời gian lớn nhất và p95. Chỉ một lần từ 1 giây trở lên cũng khiến ca này không đạt.
- FR-11 về duyệt theo tỷ lệ chỉ được thử trong dự án tách biệt. Mặc định mọi việc đều phải qua hai vòng. Đã viết theo [quy tắc đề xuất](02_Nghiep_vu.md#lay-mau-vong-2), đã qua bài thử máy chủ, chờ Lead duyệt quy tắc.
