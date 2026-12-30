# 02 · Quy tắc nghiệp vụ và phân quyền

[Tất cả vai trò](../README.md) · [Thư mục này](README.md) · Triển khai VAM trên Xtreme1 v0.9.3 · Đợt 1

## Ai được làm gì?

Một người có thể kiêm vai ở các dự án khác nhau. Với từng việc, người gán và hai người duyệt phải khác nhau. Tra lịch sử cả các lần giao trước, từ chối người từng sửa nhãn làm người duyệt. Trong một lượt duyệt, người đã cho qua vòng 1 không được làm vòng 2, kể cả khi quản lý đổi người giữa chừng. Quyền quản lý không tự cấp quyền sửa nhãn.

| Bước | Người thực hiện | Điều kiện và kết quả |
|---|---|---|
| Chưa giao → Đang gán | Quản lý | Đoạn đã nạp, khung hợp lệ, đủ ba người đúng vai. Ghi lịch sử phân công |
| Đang gán → Vòng 1 | Người gán | Đã lưu hết, dữ liệu hợp lệ, không còn lỗi chặn. Nhả khóa và chuyển cho người duyệt 1 |
| Đang duyệt → Cần sửa | Người duyệt hiện tại | Tạo ít nhất một lỗi đang mở thuộc vòng mình, có lý do, khung, nhãn hoặc vị trí thiếu vật |
| Cần sửa → Vòng 1 | Người gán | Sửa và phản hồi toàn bộ lỗi mở. Luôn nộp lại qua vòng 1 |
| Vòng 1 → Vòng 2 | Người duyệt 1 | Tất cả lỗi vòng 1 đã đóng. Lỗi vòng 2 được phép ở trạng thái đã trả lời hoặc đã đóng |
| Vòng 2 → Nghiệm thu | Người duyệt 2 | Đóng hết lỗi cả hai vòng. Tạo bản bất biến cùng số phiên bản, thời gian và người duyệt |
| Nghiệm thu → Cần sửa | Quản lý | Bắt buộc nhập lý do. Tạo phiên bản làm việc mới từ bản đã duyệt, giữ bản cũ |

## Ma trận thao tác trong một nhiệm vụ

Các cột dưới đây xét vai đang thực hiện thao tác. Một tài khoản có thể mang nhiều vai theo dự án nhưng không được dùng quyền quản lý để sửa hoặc tự duyệt.

| Hành động | Quản lý | Người gán | Duyệt 1 | Duyệt 2 |
|---|---|---|---|---|
| Giao lại và ghi lý do | Có | Không | Không | Không |
| Giữ khóa và sửa nhãn | Không | Chỉ khi đang gán hoặc cần sửa | Không | Không |
| Trả lời lỗi | Không | Chỉ khi cần sửa | Không | Không |
| Tạo, đóng hoặc mở lại lỗi | Không | Không | Lỗi vòng 1 khi đang ở vòng 1 | Lỗi vòng 2 khi đang ở vòng 2 |
| Chuyển sang vòng 2 | Không | Không | Có, nếu đủ điều kiện | Không |
| Nghiệm thu | Không | Không | Không | Có, khi hết lỗi |
| Mở lại sau nghiệm thu | Có, phải ghi lý do | Không | Không | Không |

Người được giao có thể xem nhãn trong phạm vi việc. Hai người duyệt chỉ có quyền nhận xét tại vòng mình. Người quản lý chỉ được truy cập trong dự án được giao. Thay người không xóa lịch sử. Chặn đổi vai nếu người nhận từng sửa nhãn hoặc đang giữ một trong hai vai còn lại.

## Một lỗi đi đến đâu?

`Open` là chờ người gán xử lý. `Answered` nghĩa là đã phản hồi, người báo cần kiểm tra. `Closed` là người duyệt đúng vòng đã xác nhận. Chỉ người duyệt của vòng đã tạo lỗi mới được mở lại lỗi đã trả lời khi đang ở vòng đó. Ghi lại cả câu trả lời cũ. Lỗi thiếu vật phải giữ tọa độ ngay cả khi chưa có mã nhãn.

Trong tình huống đổi nhầm mã, xe thuộc track 17 ở mốc 40 bị gán nhầm sang track 23 tại mốc 42. Đây là hai bản ghi khác nhau vì mã vật nằm trên track. Khi sửa, đưa mốc về đúng track, bảo toàn cờ và kiểm tra không còn hai hộp của cùng một xe.

Trong [ví dụ API](../02_Backend/08_API.md), dùng lỗi đơn giản hơn để thử một lần sửa. Vòng 2 báo lỗi I7 vì cạnh phải hộp a17 cắt vào thân xe ở 42 rồi trả bài. Sau khi sửa, người gán trả lời I7. Vòng 1 không được đóng I7, nhưng phải có thể chuyển tiếp nếu lỗi của mình đã đóng. Vòng 2 kiểm tra khung 40–43 rồi đóng I7 hoặc mở lại kèm lý do.

**Căn cứ.** Với tối đa hai lỗi, mô hình E03 cho 70 trạng thái có thể tới, cả 70 có đường nghiệm thu. Lọc bỏ mọi chuyển duyệt khi còn lỗi chưa đóng, tính lại từ trạng thái chưa giao và duyệt ngược từ nghiệm thu thì 17/65 trạng thái không có đường ra. Đây là mô phỏng logic. TC-06 cần thử cả hai vòng trên ứng dụng.

## Ngoại lệ cần thống nhất

- Giao lại khi có người nghỉ phải thu hồi khóa, kiểm tra lại lịch sử và ghi lý do. Nếu thay người duyệt, người mới kế thừa trách nhiệm của vòng, giữ tên tác giả gốc.
- Hai người cùng nhấn chuyển bước thì chỉ một giao dịch hợp lệ. Lần sau đọc lại trạng thái, không tạo hai sự kiện.
- Lỗi dữ liệu chặn nộp ngay từ base. Cảnh báo hình học cho phép giải trình khi bật QC nâng cao. Nếu bộ QC bắt buộc bị lỗi, giữ nháp và báo chưa kiểm tra.
