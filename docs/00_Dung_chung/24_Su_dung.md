# 24 · Hướng dẫn sử dụng theo vai trò

[Mục lục](../README.md)

Đăng nhập bằng tài khoản Lead cấp, mở **My tasks** rồi chọn việc được giao. VAM tự mở trình vẽ ảnh hoặc LiDAR đúng với loại việc. Tên nút dưới đây lấy từ bản ngày 02/01/2027. Bản này gán được hộp 2D, mặt nạ 2D và hộp 3D. Việc 3D Segmentation và HD Map mở được để xem, chưa vẽ và lưu được.

## Quản lý

1. Lead vào **Projects**, tạo dự án rồi giao vai quản lý. Lead cấp tài khoản ở trang **Accounts** với một mật khẩu tạm. Lần đăng nhập đầu, trang **Choose your password** yêu cầu người nhận đặt mật khẩu riêng.
2. Trong dự án, mục **Members**, bấm **Add member** để thêm người gán, người duyệt 1 và người duyệt 2. Với từng việc, ba người phải khác nhau.
3. Mục **Attach datasets**: chọn dataset của mình, điền **Source version**, bấm **Read frames and classes**, kiểm tra ánh xạ lớp rồi bấm **Attach to project**. Mục **Register a sequence**: kiểm tra số khung, camera rồi bấm **Register sequence**. Thiếu hiệu chuẩn thì trang báo đúng khung và camera.
   Bộ đã có người gán từ trang Datasets nằm trong dự án cùng tên. Chưa ai bắt đầu làm thì vẫn đưa sang dự án khác được. Có người đang mở để sửa, đã có nhãn, người duyệt hoặc thiết lập riêng thì làm tiếp trong dự án đó.
4. Trang tạo việc có bốn phần. **Labels** khai báo lớp, thuộc tính và Tag, sửa bằng biểu mẫu hoặc JSON. **Frames** chọn đoạn và chia khung. **Label types and people** chọn một hoặc nhiều loại nhãn và người làm. **Due date, priority and note** đặt hạn, ưu tiên và lời dặn. Thử một việc hộp ảnh trước.
5. Danh sách **Tasks** lọc được theo trạng thái. Chọn một hoặc nhiều việc để đổi người, đổi hạn, hủy hoặc khôi phục. Hủy việc không xóa nhãn.
6. Đoạn dài chia thành nhiều việc thì cùng một xe có mã khác nhau ở mỗi việc. Mục **Track links** gợi ý cặp vật ở chỗ chia, xem lại rồi bấm **Link selected**. Nhãn không đổi, gói xuất có kèm liên kết.
7. Mục **Working time** cho biết thời gian trung vị mỗi nhãn theo cách tạo: vẽ tay, AI, AI đã sửa. Chỉ tính các việc đã nghiệm thu.
8. Sau nghiệm thu, mục **Import and export** chọn bản đã khóa rồi bấm **Export VAM package**. Cũng ở đây, nhập gói vào dự án khác: đăng ký đoạn ở mục **Data** trước, chọn tệp zip, đọc báo cáo rồi bấm **Import**. Khi chỉ kiểm tra thì chưa ghi gì. Việc vừa nhập chưa có người, giao ở mục **Tasks**. Cần sửa tiếp thì dùng **Reopen task**, ghi lý do. Bản cũ vẫn giữ nguyên.

## Người gán

Mở My tasks, ưu tiên bài bị trả. Xem đúng đoạn, khung và lớp đang chọn. Kiểm tra có quyền sửa trước khi thao tác.

Muốn gán ngay một bộ dữ liệu thì mở **Datasets**, bấm vào ảnh hoặc bấm **Annotate**. Với ảnh, chọn 2D hoặc 2D Segmentation. VAM tạo việc cho bạn trong dự án riêng của bộ đó, lần sau bấm lại thì vào việc đang làm. Việc cũ đã hủy hoặc giao cho người khác thì VAM tạo việc mới. Trước khi nộp, nhờ quản lý của dự án chọn hai người duyệt.

| Việc | Thao tác mẫu | Tự kiểm |
|---|---|---|
| Hộp 2D | Nhấn B, kéo quanh xe. VAM tự cấp mã vật | Lật qua khung kế, vẫn đúng mã đó |
| Mặt nạ | N tạo mặt nạ mới, P tô, E tẩy, L đặt đỉnh | Phóng to kiểm tra nền và lỗ |
| Hộp 3D | Nhấn F, kéo quanh cụm điểm để hộp tự khít, chỉnh ba góc | Kiểm tra đáy và mũi xe |
| Điểm, chưa vẽ được | Khoanh cụm, xoay lại, bỏ phần nền | Xem số điểm, lớp và cá thể |
| Làn, chưa vẽ được | Đặt đỉnh theo chiều chạy, chọn đầu nối | Kiểm tra mũi tên và quan hệ |

Phím chính trên bản web, xem đủ bằng phím **?** trong trình vẽ:

| Việc | Ảnh 2D | Mặt nạ | LiDAR |
|---|---|---|---|
| Vẽ | B hộp, P đa giác, L đường, D điểm, E elip | P cọ, E tẩy, L đa giác, N mặt nạ mới, Shift+lăn đổi cỡ cọ | F quét cụm điểm để tạo hộp |
| Đổi khung | ← → | ← → | ← → |
| Vật qua các khung | O bị che, Shift+O ra khỏi cảnh, K mốc | | O, Shift+O, K |
| Gộp, tách, nhóm | Shift+M, Shift+S, Shift+G | Shift+M, Shift+G | Shift+M, Shift+S, Shift+G |
| Xóa, có hỏi trước | Delete | Delete, chỉ ở khung này | Delete |
| Ẩn hoặc hiện vật đang chọn | H | H | H |
| Chỉ hiện vật đang chọn, chưa chọn thì ẩn hết | Shift+H | Shift+H | Shift+H |
| Khóa hoặc mở khóa vật đang chọn | Shift+K | Shift+K | Shift+K |
| Thẻ của vật để xem và sửa tại chỗ | Chuột phải vào vật | Chuột phải vào vật | Chuột phải vào hộp, khung chiếu hoặc ảnh camera |

Khi bấm nút vẽ, chọn **Track** nếu theo dõi vật qua nhiều khung, **Shape** nếu chỉ vẽ ở một khung.

**Dùng bàn phím thay chuột.** Nhấn Tab để tới nút, Enter hoặc Space để bấm. Nút vừa bấm bằng chuột không giữ hai phím này, nên chọn công cụ xong vẫn giữ Space để kéo ảnh và nhấn Enter để khép vùng. Khi thanh khung đang được chọn bằng Tab, ← → chuyển từng khung. Ở trang 3D, Tab tới mép khung camera hoặc mép ba góc nhìn rồi nhấn phím mũi tên để đổi kích thước, Enter để về cỡ thường.

**Màu trên thanh khung.** Xanh đặc là khung đã gán, sọc chéo là còn thay đổi chưa lưu, vạch dọc là đang tải, xám là chưa gán.

**Vẽ đa giác cho mặt nạ.** Còn điểm đang vẽ dở thì chưa đổi công cụ, chọn, tạo, xóa mặt nạ hay làm lại được. Nhấn Enter để khép, cần ít nhất ba điểm, hoặc Ctrl+Z để bỏ từng điểm. Đóng trang lúc đó thì phần mềm hỏi trước.

**Tự lưu.** Phần mềm tự lưu khi sang khung, và lưu mỗi phút một lần nếu còn thay đổi. Đang vẽ dở, đang kéo hoặc đang gõ thuộc tính thì chờ xong mới lưu. Xóa cả track thì phải bấm Save để xác nhận.

**Settings.** Bấm nút Settings ở thanh trên hoặc F2 để tắt hoặc đổi thời gian tự lưu, chọn bước nhảy khung, tốc độ phát, giữ mức zoom, nội dung và cỡ chữ trên vật. Trang 2D và mặt nạ có thêm độ bão hòa màu. Các mục được nhớ trên máy đang dùng. Độ sáng, tương phản và cách tô màu vẫn ở nút View hoặc bánh răng của cột công cụ.

**Khi chuyển khung.** Track hiện từ khung vẽ đầu tiên tới trước khung đánh dấu ra khỏi cảnh, trừ những khung đã xóa riêng. Đánh dấu vật trở lại thì track hiện tiếp. Sửa hộp ở khung nào thì khung đó thành mốc và phần mềm tính các khung ở giữa. Dùng Shift+O ở khung mà xe đã ra khỏi cảnh, K để bỏ mốc và cho phép tính lại, kéo hộp sau khi bấm K thì khung đó lại thành mốc ở chỗ vừa kéo. O giữ hộp khi xe bị che. Delete xóa track ở mọi khung, còn Shape chỉ có một khung. Cả hai đều hỏi trước và hoàn tác được bằng Ctrl+Z.

**Khi gộp và tách.** Hộp tự tính vừa được kéo thì giữ như mốc, kể cả khi chưa lưu. Hai vật cùng có hình cùng loại do người sửa ở một khung thì không gộp được.

**Thẻ trong Results.** Mỗi vật mở và đóng chi tiết riêng bằng mũi tên. Nút trên thẻ nào thì sửa vật của thẻ đó. Ẩn vật chỉ đổi cách hiển thị, không đổi nhãn.

Cả ba trang xếp vật dưới lớp của nó, kèm số vật. Bấm tên lớp thì vật vẽ tiếp theo mang lớp đó. Khóa, mắt và thùng rác ở dòng lớp tác động lên mọi vật của lớp trong khung. Nút ba chấm cạnh Instances xóa mọi vật đang liệt kê, có hỏi trước và hoàn tác được.

**Tag của khung.** Ở trang 2D, bấm nút Tag (Shift+T) rồi chọn tên để mô tả cả khung, ví dụ thời tiết. Tag có thuộc tính riêng, nằm ở mục Frame tags phía trên danh sách vật. Quản lý thêm Tag và thuộc tính của nó trên trang Create của dự án.

**Khung có nhiều vật.** Thanh phía trên danh sách dùng để tìm theo ID, lọc theo lớp, trạng thái, nguồn hoặc thuộc tính và đổi thứ tự. Ô **Source** tách nhãn vẽ tay (Manual), nhãn AI nhận nguyên dạng (AI) và nhãn AI đã được sửa (AI edited). Hai loại AI có chữ nhỏ cạnh tên trong danh sách. Nhãn vừa vẽ tính là Manual, nhãn AI vừa sửa chỉ thành AI edited sau khi lưu. Riêng mặt nạ AI bị tô lại hoặc đổi lớp thì lưu thành nhãn mới, tính là Manual. Khi đang lọc, cảnh cũng chỉ hiện các vật khớp, như CVAT. Vật đang chọn vẫn được giữ lại dù sau khi sửa không còn khớp. Bấm một vật trong cảnh thì danh sách tự cuộn tới thẻ của vật đó. Ba nút bên cạnh ẩn, khóa và thu gọn mọi vật đang liệt kê. Bản 3D xếp vật theo lớp nên mỗi lớp cũng có nút ẩn và khóa.

**Khóa vật.** Vật bị khóa vẫn chọn và xem được nhưng không dời, sửa, đổi lớp hay xóa được. Khóa chỉ để tránh sửa nhầm trong tab đang mở, không lưu vào nhãn và mất khi tải lại trang, giống CVAT.

Trước khi nộp, nhấn Ctrl+S và chờ báo đã lưu. Còn cảnh báo QC thì sửa, hoặc ghi lý do giữ nguyên. Việc chưa có đủ hai người duyệt thì chưa nộp được. Nếu có lỗi bị trả, bấm từng góp ý, sửa, trả lời cách sửa và nộp lại qua vòng 1. Không tự đóng lỗi. Khi có AI gợi ý, chỉ nhận phần đã kiểm tra.

## Người duyệt 1

Mở từng việc chờ duyệt. Kiểm tra thiếu vật, lớp, biên, kích thước. Chọn vị trí rồi tạo lỗi có khung và lý do cụ thể. Ví dụ “Khung 42, cạnh phải hộp xe-17 cắt vào thân xe”. Trả bài nếu cần sửa. Khi nhận lại, xác nhận từng lỗi của vòng 1. Nếu vòng 2 còn lỗi đã trả lời, chuyển sang vòng 2 để kiểm tra.

Soát sai lớp nhanh hơn bằng nút **Labels by class** ở trang chi tiết việc. Trang này xếp ảnh nhỏ của các vật cùng lớp cạnh nhau, bấm vào ảnh để mở đúng khung trong trình vẽ. Hiện có cho hộp 2D và mặt nạ.

## Người duyệt 2

Đối chiếu cùng vật qua nhiều khung, vị trí giữa ảnh và điểm, hướng làn và quan hệ. Nếu mã xe thay đổi giữa hai mốc 40 và 42, tạo lỗi ở 42 và trả. Sau lần nộp lại, kiểm tra lại đoạn 40–43, đóng lỗi hoặc yêu cầu sửa tiếp. Chỉ nghiệm thu khi hết lỗi cả hai vòng.

## Khi gặp sự cố

- Chỉ xem được thì kiểm tra vai, bước và người đang giữ khóa. Không mở thêm tab để cố ghi.
- Mất mạng thì giữ tab, chờ kết nối rồi bấm lưu lại. Đóng hoặc tải lại tab trước khi báo đã lưu thì mất nhãn chưa lưu, vì phần mềm chưa giữ nháp nhãn trên máy. Chữ góp ý và trả lời chưa gửi được giữ trong tab, riêng cho từng tài khoản.
- Nếu có người lưu xen, trang chuyển sang chỉ xem và nêu lý do. Ghi lại phần của mình rồi tải lại trang. Chưa có màn hình so hai bản.
- Khung không tải được thì trang ở lại khung cũ. Kiểm tra mạng rồi chuyển khung lại.
- Gặp lỗi hoặc muốn đổi cách dùng thì gửi theo [hướng dẫn góp ý](../Gop_y.md): mã việc, khung, thời điểm, thao tác cuối và thông báo. Không gửi mật khẩu, ảnh có dữ liệu Waymo hoặc địa chỉ máy chung.
