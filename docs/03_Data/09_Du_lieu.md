# 09 · Dữ liệu Waymo và gói nhãn VAM

[Mục lục](../README.md)

## Nạp một đoạn

1. Chuyển đoạn Waymo v2 bằng [waymo_sang_xtreme1.py](../../code/tools/waymo_sang_xtreme1.py) trên vùng lưu trữ được cấp quyền. Mỗi lần chuyển dùng một thư mục đầu ra riêng, vì công cụ ghi đè tệp cũ. Kết quả gồm `front.zip`, `fusion.zip` và `doan.json`. Tải hai tệp ZIP lên trang Datasets. Giữ `doan.json` để đối chiếu thời điểm, tư thế xe và hộp gốc, vì trang đăng ký đoạn chưa gửi các trường này. Nếu trùng mã đoạn và phiên bản, hiển thị bản hiện có trước khi xử lý.
2. Đọc tuần tự, đếm số khung thực tế, ghi thời điểm cảm biến, ảnh gốc, điểm, hiệu chuẩn và tư thế xe. Waymo v2 không có bản đồ, khu B đọc bản đồ từ khung đầu của tệp v1 cùng mã đoạn theo [mục 15](../06_Geometry_HDMap/15_HDMap.md). Kiểm tra frame thiếu, trùng thời điểm hoặc thứ tự bất thường.
3. Lập bảng theo từng khung và camera gồm có ảnh, điểm, hiệu chuẩn, tư thế và loại nhãn tham chiếu. Thiếu nhãn chuẩn vẫn cho gán tay. Chỉ tính điểm chất lượng nơi có đáp án. Thiếu bản đồ thì chặn tạo việc chỉnh làn trên bản đồ gốc.
4. Đối chiếu số lượng và băm tệp, ghi báo cáo lỗi. Chỉ chuyển sang ready khi phần bắt buộc đã đủ. Thất bại thì cách ly lần nạp, giữ đoạn trước còn đọc được.

## Ánh xạ dữ liệu sang Xtreme1

Tạo dataset thử cho đoạn được phép dùng, đăng ký tài nguyên và xác nhận Xtreme1 mở được ảnh lẫn cảnh LiDAR. Giữ nguyên thời điểm và danh mục cảm biến trong VAM. Mỗi tham chiếu lưu đủ mã nguồn và phiên bản. Không suy ra dataId bằng phép cộng từ frame đầu.

| Ví dụ giả lập | Tham chiếu Xtreme1 | Dùng để làm gì |
|---|---|---|
| Đoạn s01, khung 42, ảnh FRONT | dataset 7, dataId 806, sensor FRONT | Cấp ảnh cho việc 12 và 13. Mỗi việc có quyền và phiên bản riêng |
| Đoạn s01, khung 42, LiDAR c42 | dataset 8, dataId 920, sensor c42 | Mở việc 14 và 15. Ghép bằng thời điểm và mã đoạn |
| Đoạn s01, làn l2 | Đối tượng bản đồ theo đoạn trong VAM | Việc 16 dùng pose của khung hiện tại để dựng hình. Khi đổi khung, mã làn không đổi |

Nếu đầu vào fusion dùng chung dataId cho nhiều cảm biến, phân biệt thêm sensor và khóa tệp. Hai dataset trong ví dụ chỉ minh họa cách ánh xạ. Kiểm tra mã lớp với ontology của từng dataset, báo lỗi khi thiếu lớp đích. Khi nạp lại cùng phiên bản, tái sử dụng ánh xạ đã xác minh, không nhân đôi dữ liệu.

## Cấu trúc gói VAM phiên bản 1

`manifest.json` chứa `schema_version`, `sequence` (sequence_id, source_key, dataset_version), `class_version`, `classes`, `coordinates`, `tasks`, `track_links`, `snapshots` và `files` là danh sách tệp có dung lượng và SHA-256. `track_links` ghi các vật giống nhau ở hai việc kề nhau, mỗi phía gồm `task` và `track`, chỉ có khi cả hai việc nằm trong gói. Gói cũ không có trường này vẫn nhập được. `frames.jsonl` lưu chỉ mục, timestamp_us, pose và tham chiếu cảm biến. `labels.jsonl` mỗi dòng một bản ghi như bên dưới. `assets/` giữ mask và tệp điểm theo khung. `history.jsonl` ghi người, phiên bản, nguồn và sự kiện nghiệm thu. Gói tham chiếu dữ liệu gốc qua mã, không tự đính kèm ảnh hoặc điểm Waymo.

Trước khi nhập, dự án đích phải đăng ký đúng đoạn nguồn, cùng `source_key`, `dataset_version` và thời điểm khung, và chưa có việc nào ở đoạn đó. Mã việc trong gói không được trùng, kể cả việc chưa hỗ trợ. `frames.jsonl` phải có đủ mọi khung của từng việc được nhập, mỗi khung một dòng.

<a id="khung-nap"></a>

### Dữ liệu khung khi đăng ký đoạn

Mỗi khung gửi `idx`, `timestamp_us`, `pose` và `assets`. Mỗi phần tử `assets` gồm `sensor_key`, `asset_key` là `image`, `cloud` hoặc `calibration`, `dataset_id`, `data_id`, thêm `file_id` nếu dữ liệu có nhiều tệp. Hiện `pose` có `{"world_from_vehicle": ma trận 4×4}`, nội suy hộp 3D trong hệ thế giới dùng trường này. Công cụ [waymo_sang_xtreme1.py](../../code/tools/waymo_sang_xtreme1.py) đã ghi tư thế xe và thời điểm chụp từng camera vào `doan.json`, nhưng trang web chưa gửi lên. Khi làm FR-18, thêm vào `pose`: `shots` theo tên camera như trong `doan.json` và `map_pose_offset` gồm ba số theo mét. Thiếu trường nào thì phần đó báo chưa đủ dữ liệu, không dùng số 0 thay.

### Đối chiếu một đoạn mẫu giữa các tệp

Đây là trích đoạn giả lập cho [kịch bản xe 17](../01_PM_BA/04_Ke_hoach.md#xe-17). Phần sau minh họa riêng trường `tasks` của manifest. Bản xuất đầy đủ còn phải có thông tin nguồn, phiên bản, bản nghiệm thu và tệp như trên. `first_idx` và `last_idx` đều thuộc phạm vi giao việc. Chỉ nhiệm vụ hộp có `box_mode`.

```json
{
  "tasks": [
    {"task":12,"kind":"box2d","first_idx":40,"last_idx":43,"box_mode":"manual"},
    {"task":13,"kind":"mask2d","first_idx":40,"last_idx":43},
    {"task":14,"kind":"box3d","first_idx":40,"last_idx":43,"box_mode":"manual"},
    {"task":15,"kind":"points3d","first_idx":40,"last_idx":43},
    {"task":16,"kind":"lane","first_idx":40,"last_idx":43}
  ]
}
```

| frame trong frames.jsonl | timestamp_us giả lập | Dùng để kiểm tra |
|---|---|---|
| 40 | 1.000.000 | Mốc đầu của hai hộp |
| 41 | 1.100.000 | Ở giữa theo thời gian, chưa có nhãn tay |
| 42 | 1.200.000 | Hộp bị che, ảnh FRONT và đám mây c42 |
| 43 | 1.300.000 | Mốc ra khỏi cảnh |

Các số trong tệp là số nguyên, không có dấu phân nhóm. Khi thử lại với thời điểm 41 bằng 1.050.000 µs, tỷ lệ nội suy là 0,25. Lúc đó x trên ảnh bằng 97 px. Kết quả 98 px ở lần thử này cho thấy bộ tính có thể đang dùng số thứ tự khung.

### Hộp 2D và 3D được lưu theo track

Một dòng tương ứng một track của một nhiệm vụ và một camera nếu là 2D. Giữ mã vật `track` ổn định giữa các loại. `id` là mã bản ghi trong nhiệm vụ. Một lần sửa khung chính tăng `rev` của cả track.

Người gán chọn một trong hai kiểu khi vẽ, giống Track và Shape của CVAT. **Theo dõi** là vật đi qua nhiều khung, có mã vật `track`, có thể nội suy. **Một khung** là hình chỉ nằm ở một khung, `track` là null, có đúng một mốc đang hiện và `excluded_frames` rỗng, không nội suy sang khung khác. Một hình một khung có thể chuyển sang theo dõi bằng cách cấp mã vật. Không có chiều ngược lại. Quy tắc này áp dụng cho hộp 3D, hộp 2D và các hình khác trên ảnh.

| Trường | Cách lưu và phục hồi |
|---|---|
| `data.keyframes` | Mảng không rỗng, sắp tăng theo `frame` tính từ 0 ở đầu đoạn gốc, giữ nguyên khi chia việc, không trùng và nằm trong phạm vi nhiệm vụ. Mỗi phần tử là một khung chính do người dùng hoặc nguồn nhập xác định. Khung nội suy không tự trở thành khung chính |
| `data.excluded_frames` | Danh sách số khung bị xóa riêng trên track này. Lưu tăng dần, không lặp, trong phạm vi nhiệm vụ và không trùng mốc. Xuất cả mảng rỗng. Chỉ với gói cũ chưa hỗ trợ xóa riêng mới mặc định mảng rỗng khi đọc, ghi cảnh báo nếu không biết lịch sử xóa |
| `occluded` | Boolean bắt buộc. Khi vật bị che nhưng còn trong cảnh, giữ hình học, mã vật và trạng thái bị che. Không xóa hình chỉ vì bị che |
| `outside` | Boolean bắt buộc. Từ khung đầu tiên có giá trị true, không hiển thị hay sinh hộp đến khi có mốc mới với giá trị false. Không nội suy xuyên khoảng vắng mặt |
| `box2d` | `data.camera` và từng khung có `x, y, w, h` theo pixel ảnh gốc, góc trên trái và kích thước dương. Bộ chuyển đổi dùng `w=x2−x1`, `h=y2−y1` khi nhận hai góc. Hộp xoay thêm `rotation` như bảng dưới |
| `box3d` | `data.space` là ego. `data.size` là dài, rộng, cao mặc định theo mét. Mỗi mốc có `center` và quaternion đơn vị `rotation` theo thứ tự w, x, y, z. Mốc có `size` riêng thì dùng thay cho mặc định, và các khung nội suy giữa hai mốc đổi dần theo. Không rút hộp nghiêng về một góc yaw |

#### Các hình khác trên ảnh

Nhiệm vụ `kind=box2d` nhận thêm các hình của Xtreme1 và CVAT. Mỗi nhãn ghi `kind` riêng, cách lưu mốc, cờ, xóa khung và khôi phục giống hộp 2D. Một vật (`track`) có thể vừa có hộp vừa có đa giác, nhưng mỗi loại chỉ có một nhãn trên một camera. Mọi tọa độ là pixel ảnh gốc.

| `kind` | Trường trong từng mốc | Điều kiện |
|---|---|---|
| `box2d` | `x, y, w, h`, `rotation` nếu xoay | Hộp thẳng nằm trong ảnh. Hộp xoay quanh tâm, chỉ cần tâm nằm trong ảnh |
| `polygon2d` | `points`, `holes` nếu có lỗ | Mỗi vòng có ít nhất 3 đỉnh khác nhau, có diện tích, nằm trong ảnh. Không lặp đỉnh đầu ở cuối |
| `polyline2d` | `points` | Ít nhất 2 đỉnh khác nhau, nằm trong ảnh |
| `points2d` | `points` | Ít nhất 1 điểm, nằm trong ảnh |
| `ellipse2d` | `cx, cy, rx, ry`, `rotation` nếu xoay | Bán kính dương, tâm nằm trong ảnh |
| `cuboid2d` | `points` | Đúng 8 góc: mặt trước theo thứ tự trên trái, trên phải, dưới phải, dưới trái, rồi mặt sau cùng thứ tự. Tâm nằm trong ảnh |
| `tag2d` | Không có hình | Gắn lớp cho cả khung |

`points` là danh sách `[x, y]`, tối đa 5.000 đỉnh. `rotation` tính bằng độ theo chiều kim đồng hồ, từ 0 đến dưới 360, bỏ trường này khi bằng 0. Trường lạ bị từ chối với HTTP 422 INVALID_LABEL. Bản VAM trước đợt này không nhập được gói có các loại mới.

<a id="thuoc-tinh"></a>

#### Thuộc tính, thứ tự trước sau và nhóm

| Trường | Cách lưu |
|---|---|
| `data.attributes` | Thuộc tính chung của vật, dạng mã thuộc tính và giá trị. Với mặt nạ, nơi này giữ cả thuộc tính đổi theo khung vì mỗi mặt nạ chỉ thuộc một khung |
| `attributes` trong mốc | Bộ đầy đủ các thuộc tính đổi theo khung, có hiệu lực đến mốc kế tiếp |
| `z` trong mốc, `data.z` với mặt nạ | Thứ tự trước sau trên ảnh, số nguyên từ -100000 đến 100000, số lớn nằm trên. Bỏ trường này khi bằng 0. Hộp 3D và thẻ khung không có |
| `data.group` | Số nguyên từ 1. Các vật cùng số trong một nhiệm vụ thuộc một nhóm. Không có trường này là không thuộc nhóm nào |

Ví dụ một mốc: `{"frame":40,"x":96,"y":80,"w":80,"h":60,"occluded":false,"outside":false,"attributes":{"den_phanh":true},"z":2}`. Hộp nội suy lấy thuộc tính và thứ tự của mốc trước, không nội suy các giá trị này. Danh mục lớp trong `manifest.json` ghi kèm khai báo thuộc tính. Khi nhập, dự án đích được thêm các thuộc tính còn thiếu. Nếu dự án đích đã có cùng mã nhưng khác kiểu, từ chối gói với 409.

Quy ước VAM cho mốc ra khỏi cảnh là `outside=true` và `occluded=false`. Mốc này được phép thiếu hình học. Nếu nguồn có hình học tại mốc ra khỏi cảnh, giữ lại để xuất lại nhưng không vẽ hộp. Riêng khi nhập gói có cả hai cờ đúng, giữ `outside=true`, đổi `occluded=false` và ghi cảnh báo kèm mã nhiệm vụ, mã track, khung, hai giá trị gốc và kết quả chuẩn hóa. Không sửa tệp nguồn. Khi ghi trực tiếp qua API, từ chối cặp này với HTTP 422 INVALID_LABEL. Không tự suy diễn cờ còn thiếu. Mặt nạ và nhãn điểm vẫn gắn với từng khung, làn đường gắn với đoạn.

<a id="tep-diem"></a>

### Tệp điểm theo khung

Mỗi khung của nhiệm vụ `points3d` có một tệp `assets/points/{task}/{frame}.label.gz`. Mỗi vật vẫn là một dòng riêng trong `labels.jsonl`. Dòng đó giữ mã, lớp, track, phiên bản. Tệp giữ vật nào gồm những điểm nào.

- **Nội dung tệp** sau khi giải nén là một số nguyên không dấu 32 bit, little-endian, cho mỗi điểm. 16 bit thấp là mã số lớp, 16 bit cao là `instance`. Số 0 là điểm chưa gán. Cách xếp bit giống SemanticKITTI, bảng mã lớp là của VAM.
- **Thứ tự điểm** đúng thứ tự trong tệp LiDAR gốc, kể cả khi giao diện giảm bớt điểm. Độ dài phải bằng 4 byte nhân số điểm. Ghi SHA-256 của tệp LiDAR vào bản ghi khung. Nếu tệp LiDAR đổi, chặn áp nhãn cũ.
- **Mã số lớp** nằm trong danh mục, từ 1 đến 65.535, không đổi và không dùng lại. Manifest chép kèm bảng mã. Bảng số ở [ngay dưới](#ma-lop).
- **`instance`** từ 1 đến 65.535, duy nhất trong nhiệm vụ và giữ nguyên cho cùng `track` trên mọi khung. Giá trị 0 dành cho lớp không đếm từng cái như mặt đường. Khi đó mỗi lớp có một dòng nhãn cho mỗi khung và không có `track`.
- **`point_count`** là số điểm của vật trong khung, dùng để đối chiếu. Mỗi cặp lớp và `instance` trong tệp phải có đúng một dòng nhãn, và ngược lại.

<a id="ma-lop"></a>

| Mã | Lớp | `key` | Đếm từng vật |
|---:|---|---|---|
| 1 | Xe | `vehicle` | Có |
| 2 | Người đi bộ | `pedestrian` | Có |
| 3 | Xe đạp có người đi | `cyclist` | Có |
| 4 | Biển báo | `sign` | Có |
| 5 | Mặt đường | `road_surface` | Không, `instance=0` |
| 6 | Nhà | `building` | Không, `instance=0` |
| 7 | Cây | `vegetation` | Không, `instance=0` |

Bảng này được đưa vào migration V12. V12 đã gộp nên không đổi mã cũ, chỉ thêm mã mới bằng migration kế tiếp.

Ví dụ khung 42, xe 17 gồm các điểm 2, 7, 18. Nếu mã lớp xe là 1 thì ba vị trí đó có giá trị 17 × 65.536 + 1 = 1.114.113, các vị trí khác bằng 0.

**Phiên bản theo từng vật.** Mỗi lần lưu tạo tệp mới, không ghi đè tệp cũ. Máy chủ so tệp mới với tệp đang dùng để biết vật nào đổi điểm. Danh sách đó phải khớp các nhãn khai trong yêu cầu, nếu thừa hoặc thiếu thì từ chối cả lô. Chỉ vật có đổi mới tăng `rev`. Lấy điểm từ xe A sang xe B thì cả hai tăng. Mỗi phiên bản nhãn trỏ tới tệp của lần lưu đó, nên mở lại bản cũ chỉ cần lọc theo lớp và `instance`. Chỉ xóa tệp khi không còn phiên bản hoặc bản nghiệm thu nào trỏ tới.

**Góp ý theo từng vật.** Góp ý gắn với mã nhãn như các loại khác, kèm khung và vị trí. Khi vật bị xóa, góp ý vẫn còn vị trí. Với mặt đường, nhà, cây, vị trí là bắt buộc vì một nhãn trải khắp khung.

Đo trên 12 khung của ba đoạn đang dùng, khoảng 168–184 nghìn điểm mỗi khung. Tệp chưa nén khoảng 0,7 MB. Khi chỉ gán vật, lấy điểm nằm trong hộp 3D có sẵn, tệp nén còn 1–8 KB. Nhãn cả cảnh của Waymo cho lần phản xạ đầu của LiDAR nóc nén còn 11–15 KB mỗi khung, đo trên 3 khung. Nhãn vẽ tay có thể lớn hơn.

### Dữ liệu làn và biên

Trong gói VAM, `successors` chứa các mã làn kế tiếp, `predecessors` là danh sách suy ra từ chiều ngược. Cả hai phải khớp khi nhập. `neighbors` lưu các đoạn lân cận, `boundaries` tham chiếu biên và vạch dùng chung. Mảng rỗng biểu thị không có quan hệ đã ghi. Xem [ví dụ xóa một làn](../06_Geometry_HDMap/15_HDMap.md) để kiểm tra chiều và phạm vi.

### Mẫu labels.jsonl

Mỗi dòng là một đối tượng JSON riêng. Xe 17 có hộp tại 40, bị che nhưng vẫn có hộp tại 42 và ra khỏi cảnh từ 43. Khung 41 bỏ trống có chủ ý trong ví dụ đầu để thử cách hiển thị giữa hai mốc. Ngay sau đó là cách thử xóa riêng khung này.

```jsonl
{"task":12,"id":"a17","rev":6,"kind":"box2d","class":"vehicle","track":"xe-17","source":"manual","data":{"camera":"FRONT","excluded_frames":[],"keyframes":[{"frame":40,"x":96,"y":80,"w":80,"h":60,"occluded":false,"outside":false},{"frame":42,"x":100,"y":80,"w":80,"h":60,"occluded":true,"outside":false},{"frame":43,"occluded":false,"outside":true}]}}
{"task":13,"id":"m17","rev":1,"kind":"mask2d","frame":42,"class":"vehicle","track":"xe-17","source":"manual","data":{"camera":"FRONT","mask":"assets/m17.png","width":1920,"height":1080}}
{"task":14,"id":"b17","rev":1,"kind":"box3d","class":"vehicle","track":"xe-17","source":"manual","data":{"space":"ego","excluded_frames":[],"size":[4,1.8,1.6],"keyframes":[{"frame":40,"center":[11,1,0.8],"rotation":[1,0,0,0],"occluded":false,"outside":false},{"frame":42,"center":[12,1,0.8],"rotation":[1,0,0,0],"occluded":true,"outside":false},{"frame":43,"occluded":false,"outside":true}]}}
{"task":15,"id":"p17","rev":1,"kind":"points3d","frame":42,"class":"vehicle","track":"xe-17","source":"manual","data":{"cloud":"c42","instance":17,"point_count":3}}
{"task":16,"id":"l2","rev":1,"kind":"lane","class":"lane","source":"manual","data":{"space":"world","centerline":[[0,0,0],[10,0,0]],"successors":[],"predecessors":[],"neighbors":[],"boundaries":[]}}
```

### Vạch và biên trong nhiệm vụ bản đồ

Dòng bổ sung cho `labels.jsonl` ở việc 16. M1 là vạch trong ví dụ A ở [mục 15](../06_Geometry_HDMap/15_HDMap.md). Làn l2 ở trên độc lập với A. Ví dụ này bổ sung một đối tượng, không tạo loại nhiệm vụ thứ sáu.

```json
{"task":16,"id":"M1","rev":1,"kind":"boundary","class":"lane_line","source":"manual","data":{"space":"world","boundary_type":"broken_white","polyline":[[0,1.8,0],[10,1.8,0]]}}
```

Dùng `kind=boundary` cho cả vạch lẫn biên. Vạch dùng lớp `lane_line`, mép đường dùng lớp `road_edge`. Danh sách `boundary_type` ở [mục 15](../06_Geometry_HDMap/15_HDMap.md). Đường gấp khúc có ít nhất hai đỉnh phân biệt, tọa độ hữu hạn theo mét trong hệ world. Lưu một bản ghi cho mỗi mã. `range` trong tham chiếu biên chỉ đỉnh trên tim làn, không phải chỉ số trên polyline của M1. Khi nhập, lập bảng mã trước khi kiểm tra tham chiếu. Chặn xóa vạch còn được tham chiếu nếu chưa gỡ liên kết trong cùng giao dịch.

**Đọc dữ liệu cũ.** Với bản gốc dùng `task_id`, `track_id` và `class_id`, đổi sang `task`, `track` và mã lớp theo bảng đối chiếu. Giữ nguyên toàn bộ mốc và cờ hợp lệ. Việc hộp thiếu `box_mode` bị từ chối khi nhập, nên xác nhận và điền `manual` hoặc `interpolate` trước. Nếu chỉ có các hộp rời từ bản nháp trước thì không thể khôi phục chắc chắn đâu là khung chính hoặc lúc vật bị che. Đánh dấu cần xác nhận, yêu cầu đối chiếu nguồn trước khi nhập chính thức. Không gán đồng loạt hai cờ bằng false.

## Cách quyết định một khung có hộp hay không

Áp dụng cùng quy tắc cho giao diện gán, màn hình duyệt, máy chủ, QC và bản xuất theo khung. Thời gian lấy từ `frames.jsonl` qua khóa đoạn và chỉ số khung. Không suy thời gian từ số thứ tự. HDMap dùng hệ thế giới và mã đoạn. Hộp ảnh dùng hệ pixel của camera. Nhãn điểm tham chiếu hệ của đám mây nguồn.

| Thứ tự xét | Kết quả |
|---|---|
| 1. Track đã xóa hoặc khung thuộc `excluded_frames` | Không có hộp. Chặn cả nội suy, sao chép hàng loạt và gợi ý tự động ở khung đã xóa |
| 2. Có mốc ở đúng khung | Nếu `outside=true` thì ẩn. Ngược lại hiện hình học đã lưu, kể cả khi `occluded=true` |
| 3. Không có mốc, chế độ `manual` | Không vẽ hộp. Hiện “Chưa gán” hoặc “Đã ra khỏi cảnh” khi mốc trước là outside. Không sao chép hộp gần nhất |
| 4. Chế độ `interpolate`, mặc định của nhiệm vụ mới | Track có mặt ở mọi khung từ mốc đầu cho tới mốc outside, giống CVAT. Giữa hai mốc đều trong cảnh thì nội suy. Sau mốc cuối, hoặc khi mốc kế tiếp là outside, giữ hình và cờ của mốc trước. Đa giác, đường, điểm, elip và hộp khối trên ảnh cũng giữ hình của mốc trước. Trước mốc đầu thì để trống. Không áp dụng cho hình một khung, thẻ khung và mặt nạ |

Hộp 3D giữ nguyên vị trí trong hệ thế giới. Khung hoặc mốc thiếu tư thế xe thì tính trong hệ xe, giao diện nhắc người gán kiểm tra các khung đó. Lấy trạng thái bị che của mốc trước đến mốc tiếp theo. Khung bị loại chỉ bị chặn tại đúng vị trí đó. Các khung khác vẫn xét mốc trước và mốc sau của nó. Nội suy bật sẵn cho nhiệm vụ mới. Nhiệm vụ cũ đang ở `manual` được trình vẽ đổi sang `interpolate` khi người gán mở với khóa sửa, phiên bản nhiệm vụ tăng theo. Muốn kiểm ở chế độ gán tay thì dùng API hoặc mở chỉ xem. Lưu `box_mode` theo nhiệm vụ trong manifest và bản nghiệm thu. Chỉ đổi chế độ trên bản đang sửa sau khi xem trước và ghi lịch sử, không tự thay đổi kết quả đã duyệt khi nâng phiên bản. Hộp nội suy là kết quả tính, không thêm vào `keyframes` cho đến khi người dùng sửa hoặc xác nhận thành mốc.

### Ví dụ xe 17

| Khung | Chế độ `manual` | Chế độ `interpolate` | Sau khi xóa riêng 41 |
|---|---|---|---|
| 40 | Hộp đã lưu | Giữ nguyên | Giữ nguyên |
| 41 | Chưa gán | Có hộp nếu đủ điều kiện. Với thời gian cách đều, x trên ảnh là 98 px | Không có hộp, kể cả sau nhập lại |
| 42 | Có hộp, bị che | Giữ nguyên | Giữ nguyên |
| 43 | Đã ra khỏi cảnh | Ẩn đến mốc hiện lại | Vẫn là mốc ra khỏi cảnh |

### Xóa một khung khác gì bỏ mốc?

- **Xóa riêng khung f** dùng khi đọc dữ liệu cũ hoặc gọi API với `scope=frame`. Phím Delete trên trình vẽ xóa cả track, còn khung không thấy vật thì đánh dấu ra khỏi cảnh. Lệnh áp dụng với một hộp đang hiện hoặc một mốc ra khỏi cảnh, hệ quả của trường hợp sau ở [mục 08](../02_Backend/08_API.md). Nếu là mốc đã lưu, bỏ toàn bộ phần tử f khỏi `keyframes`, kể cả hai cờ. Nếu là hộp nội suy, không cần xóa mốc nguồn. Ghi f vào `data.excluded_frames` trong cùng giao dịch. Ví dụ sau khi xóa 41, giữ các mốc 40, 42, 43 và lưu `"excluded_frames":[41]`. Không đổi mã xe hoặc đặt outside. Không tác động camera hay nhiệm vụ khác.
- **Giữ các khung bên cạnh.** Áp dụng khi xóa mốc có hộp. Nếu xóa mốc làm thay đổi đường nội suy, hiển thị trước vùng bị ảnh hưởng. Khi đang nội suy, tìm khung đang hiện gần nhất mỗi phía trong khoảng bị ảnh hưởng, bỏ qua các khung đã loại và dừng ở mốc outside. Chốt các hộp đang được tính thành mốc giữ nguyên hình học và cờ trước khi bỏ mốc, ghi nguồn và gộp trong cùng lần hoàn tác. Không tạo mốc cho khung trống, đã loại hoặc đã ra khỏi cảnh. So lại các khung còn lại trước khi ghi. Nếu bất kỳ khung khác nào đổi hình, trạng thái hoặc cờ ngoài dự kiến, hủy toàn bộ thao tác và báo đoạn bị ảnh hưởng. Nếu chỉ còn một mốc có hộp, yêu cầu xác nhận xóa cả track hoặc hủy, không âm thầm xóa cả chuỗi.
- **Bỏ mốc bằng K** cho phép tính lại hộp từ các mốc còn lại khi bật nội suy. Không tạo dấu xóa. Kéo hộp rồi mới bấm K thì vẫn tính lại, bấm K rồi kéo thì khung đó lại là mốc. Áp dụng K tại mốc có hộp và có mốc liền trước ở trong cảnh. Không bỏ được mốc đầu và mốc ngay sau khoảng ra khỏi cảnh. Muốn thay đổi khoảng ra khỏi cảnh, dùng thao tác riêng có xem trước. **Shift+O** đánh dấu ra khỏi cảnh từ f đến mốc hiện tiếp theo. **Delete** cần xác nhận xóa toàn track.
- **Khôi phục** phải do người dùng chủ động hoàn tác hoặc vẽ lại với xác nhận. Hoàn tác khôi phục đúng tập mốc, cờ và danh sách loại trước khi xóa. Vẽ lại chỉ gỡ f khỏi danh sách loại và tạo mốc tại f. Ghi phiên bản mới cho mỗi thao tác đã lưu.

## Đối chiếu khi nhập lại

- Mở dự án trống có đúng dữ liệu nguồn. Kiểm tra phiên bản, kích thước, băm và đường dẫn an toàn trước khi giải nén. Từ chối mã trùng và tham chiếu vượt phạm vi. Hiển thị số bản ghi hợp lệ và lỗi trước khi xác nhận.
- Giữ mã nguồn của vật riêng với mã nội bộ mới. Không dùng `frontId` tạm ở trình vẽ làm mã track. So theo đoạn, khung, cảm biến, mã vật và loại nhãn. Khi nhập sang dataset mới, lập bảng đổi mã trước khi dựng lại quan hệ.
- So với bản chuẩn hóa đã ghi trong báo cáo nhập. Xuất lại một lần và nhập vào dự án trống khác phải giữ nguyên trạng thái, không phát sinh cảnh báo cờ lần hai.
- So `box_mode`, `excluded_frames`, danh sách khung chính và từng cặp cờ của cùng track trước khi so hình học. Trong mẫu trên phải còn đúng [40, 42, 43] cho cả hai loại hộp và không có hộp hiển thị ở 43.
- So mặt nạ đã giải mã, từng chỉ số điểm cùng lớp và cá thể, tập cạnh làn có hướng và các ngưỡng hình học ở [22 · Bộ ca kiểm thử và biên bản](../09_QA/22_Test_cases.md). Báo mã đầu tiên sai, tổng thiếu, thừa và đổi. Sai bất kỳ trường bắt buộc thì hủy lần nhập. Bản hiện tại chỉ nhập việc `box2d`, `mask2d`, `box3d`. Hai loại còn lại nằm ở `unsupported` trong báo cáo, xem trước khi xác nhận nhập.
- Xuất và nhập COCO, KITTI theo TC-23. Hiện chưa có hai định dạng này. Mỗi định dạng viết ở tệp riêng. Loại hình nhận được, hệ tọa độ và tên tệp ghi trong mô tả PR, khu D đưa vào đây khi gộp. Ghi rõ mất trường nào như track, quan hệ làn và hệ tọa độ, giữ gói VAM để phục hồi. Nếu định dạng đích thiếu dấu xóa, bỏ hộp ở khung đó khi xuất và ghi trường mất trong manifest. Không coi lần nhập lại định dạng rút gọn là khôi phục đầy đủ.
