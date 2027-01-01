# 15 · Biên tập bản đồ HDMap

[Tất cả vai trò](../README.md) · [Thư mục này](README.md)

**Hiện trạng ngày 31/12/2026.** Mở được việc bản đồ để xem, chưa vẽ và chưa lưu được. Cơ sở dữ liệu đã có loại nhãn, lớp và bảng quan hệ làn. Nội dung dưới là yêu cầu cho người làm.

Thêm lớp bản đồ vào `frontend/pc-tool/src/vam/map/`. Dùng cùng camera và lựa chọn khung với đám mây điểm. Lưu qua nhiệm vụ `lane` của VAM, tách khỏi lệnh lưu danh sách vật của Xtreme1. Đổi góc nhìn hoặc khung không tạo phiên bản làn mới.

## Dữ liệu cần bảo toàn

Bản đồ tồn tại theo đoạn trong hệ thế giới. Khung đang xem quyết định vị trí xe và nền LiDAR. Tim làn là dãy điểm có thứ tự theo chiều lưu thông. Biên và vạch là đối tượng riêng có mã, loại và phạm vi áp dụng. Giữ mã gốc kể cả khi giao diện chỉ hiển thị một phần.

E11 đọc được 235 làn, 213 cặp nối tiếp, 426 tham chiếu trước và sau, 528 quan hệ lân cận, 18 làn không có biên. Thiếu biên là tình huống có thể có ở dữ liệu gốc. Không tự sinh biên chỉ để hết cảnh báo.

Mỗi đoạn chỉ có một nhiệm vụ `lane`. Nếu tạo thêm, máy chủ từ chối, để không có hai bản đồ khác nhau cho cùng một đoạn.

## Phạm vi và nạp từ Waymo v1

Sáu loại: tim làn, vạch, mép đường, vạch qua đường, gờ giảm tốc, biển dừng, theo [mục 04](../01_PM_BA/04_Ke_hoach.md#diem-hdmap). Ba loại đầu đã có cách lưu bên dưới. Ba loại sau dùng hai kiểu hình trong hệ thế giới, đã khai báo ở V12 nhưng chưa có phần lưu: vùng khép kín cho vạch qua đường và gờ giảm tốc, điểm cho biển dừng.

<a id="kieu-moi"></a>

| Loại | `kind` | `class` | `data` |
|---|---|---|---|
| Vạch qua đường | `map_area` | `crosswalk` | `{"space":"world","polygon":[[x,y,z],...]}`, ít nhất ba đỉnh, không lặp lại đỉnh đầu |
| Gờ giảm tốc | `map_area` | `speed_bump` | Như trên |
| Biển dừng | `map_point` | `stop_sign` | `{"space":"world","position":[x,y,z],"lanes":["mã làn"]}` |

Bảng này được đưa vào migration V12. V12 đã gộp nên không đổi kiểu cũ, chỉ thêm kiểu mới bằng migration kế tiếp.

Bản Waymo v2 không có bản đồ, nên đọc từ tệp v1 cùng mã đoạn. Bản đồ chỉ nằm ở khung đầu.

| Waymo v1 | VAM |
|---|---|
| `lane.polyline` | `centerline`, giữ thứ tự đỉnh |
| `entry_lanes`, `exit_lanes` | `predecessors`, `successors` |
| `left_neighbors`, `right_neighbors` | `neighbors` kèm `side` và hai phạm vi đỉnh |
| `left_boundaries`, `right_boundaries` | `boundaries` kèm `side` và `range` |
| `road_line` | `kind=boundary`, lớp `lane_line` |
| `road_edge` | `kind=boundary`, lớp `road_edge` |
| `crosswalk`, `speed_bump` | `kind=map_area` |
| `stop_sign` | `kind=map_point`, giữ danh sách làn trong `lanes` |

`boundary_type` nhận `broken_white`, `solid_white`, `double_solid_white`, `broken_yellow`, `double_broken_yellow`, `solid_yellow`, `double_solid_yellow`, `passing_double_yellow` cho vạch, `road_edge` và `road_edge_median` cho mép đường, `unknown` cho cả hai. Mười loại đầu lần lượt ứng với tám loại vạch và hai loại mép đường của Waymo.

Báo cáo nạp đếm riêng từng loại, và nêu số đối tượng chưa nạp như lối vào nhà. Không bỏ qua âm thầm.

**Độ lệch của bản đồ.** Giữ nguyên tọa độ bản đồ. Lưu `map_pose_offset` của từng khung, rồi cộng vào điểm LiDAR đã đổi sang hệ thế giới khi hiển thị hoặc đo cùng bản đồ. Chỉ cộng một lần. Ở ba đoạn đang dùng, khung cuối lệch tới 0,74 m theo chiều cao, nên bỏ bước này thì làn sẽ nổi hoặc chìm so với mặt đường.

## Biên tập và lưu quan hệ

| Lệnh | Cách thực hiện | Điều phải giữ |
|---|---|---|
| Vẽ, chỉnh | Chọn L, đặt từ hai điểm phân biệt, xem lại cao độ trong góc nghiêng | Tọa độ thế giới, hướng, mã làn. Không sửa làn bên cạnh khi kéo nhầm biên dùng chung |
| Bắt dính | Hiện điểm gần và khoảng cách trước khi nhận | Điểm trùng không tự tạo quan hệ giao thông |
| Nối | Chọn cuối A rồi đầu B, xem chiều mũi tên | Lưu A→B một lần. Khi xuất, A.successors có B và B.predecessors có A |
| Tách | Chọn vị trí tạo A1 và A2 | Chuyển đầu vào tới A1, đầu ra từ A2, nối A1→A2, rà lại phạm vi biên và hàng xóm |
| Xóa | Hiện danh sách cạnh và phần tử tham chiếu bị ảnh hưởng | Gỡ đủ hai chiều trong cùng giao dịch. Không nối tắt nếu chưa xác nhận |
| Hoàn tác | Khôi phục cả nhóm thay đổi | Khôi phục hình học, mã và quan hệ, kể cả biên dùng chung |

Ví dụ TC-17, tạo A→B→C và A→D. Sau xóa B, chỉ còn A→D. Nếu còn C.predecessors chứa B hoặc tự thêm A→C thì thất bại. Lưu, mở lại ở máy khác và kiểm tra gói xuất.

### Dữ liệu đối chứng cho TC-17

Đặt bốn làn ở cùng một đoạn. Đầu tiên nối A→B→C, sau đó tạo nhánh A→D. Chụp cả hai chiều trước và sau khi xóa B. Mỗi ô liệt kê các mã trong mảng, dấu ∅ chỉ mảng rỗng.

| Làn | Trước, predecessors | Trước, successors | Sau, predecessors | Sau, successors |
|---|---|---|---|---|
| A | ∅ | B, D | ∅ | D |
| B | A | C | Đã xóa | Đã xóa |
| C | B | ∅ | ∅ | ∅ |
| D | A | ∅ | A | ∅ |

Có 3 cạnh trước và 1 cạnh sau. Đếm mỗi cạnh một lần theo `successors`. Khi hoàn tác, cả ba cạnh và bốn làn phải trở lại. Nếu gói nhập có A→D nhưng D không liệt kê A ở chiều ngược, từ chối và báo đúng cặp mã.

**Tăng phiên bản khi đổi liên kết.** Máy khách gửi task_rev và base_rev của đối tượng trực tiếp thao tác. Máy chủ khóa dòng nhiệm vụ trước khi tìm các cạnh liên quan. Khi xóa B, tăng rev của B, A và C mỗi mã đúng một lần. Giữ nguyên rev của D. Tăng task_rev một lần, trả đủ ba mã kể cả dấu xóa của B. Khi nối hai làn thì cả hai đầu đều đổi rev. Nếu cùng làn thay đổi nhiều cạnh trong một lô vẫn chỉ tăng một lần. Nếu task_rev cũ, hủy toàn bộ và trả 409. Hoàn tác là lần ghi mới, không giảm phiên bản. Xem [ví dụ API](../02_Backend/08_API.md) và [bản ghi M1](../03_Data/09_Du_lieu.md).

**Ví dụ tham chiếu hình học.** Làn A có 6 đỉnh đánh số 0–5. Phạm vi `[1,4]` gồm cả hai đầu, tính theo hướng của hình học tương ứng. Mẫu dưới minh họa hai trường của A trong một cảnh riêng có làn E và vạch M1.

```json
{
  "neighbors":[{"lane_id":"E","side":"left","range":[1,4],"neighbor_range":[0,3]}],
  "boundaries":[{"boundary_id":"M1","side":"left","range":[1,4]}]
}
```

Gói lưu hình học M1 một lần với mã, loại vạch và đường gấp khúc trong hệ thế giới. Khi tách hoặc thêm đỉnh, tính lại cả hai phạm vi, kiểm tra giới hạn trên từng đường. Thiếu đối tượng M1 đã tham chiếu là lỗi nhập. Làn có `boundaries=[]` từ nguồn được giữ nguyên.

## Kiểm soát chất lượng

Chặn mã trùng, cạnh trỏ đến làn đã xóa, đỉnh không hữu hạn và làn rỗng. Cảnh báo đầu mút gần dưới 1 m chưa nối, cho người dùng bỏ qua kèm lý do nếu khác hướng hoặc khác cao độ. Kiểm tra TC-37 trên vùng có mặt đường quan sát được. Đo trung vị sai lệch cao độ, ngưỡng 5 cm. Ghi riêng tỷ lệ làn không có điểm tham chiếu. Nếu nền lệch hàng loạt, kiểm tra [10 · Hình học và hệ tọa độ](10_Hinh_hoc.md) trước khi kéo sửa tim làn.
