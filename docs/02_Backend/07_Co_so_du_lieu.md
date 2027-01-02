# 07 · Mô hình dữ liệu và ràng buộc

[Mục lục](../README.md)

## Sơ đồ logic

Bảng mới dùng tiền tố `vam_` trong cùng MySQL với Xtreme1. Tên trong sơ đồ rút gọn tiền tố. USER là người dùng Xtreme1. PROJECT là dự án VAM có tập thành viên riêng. Mọi khóa tham chiếu dùng cùng kiểu với khóa nguồn.

```mermaid
erDiagram
 PROJECT ||--o{ MEMBER : has
 USER ||--o{ MEMBER : joins
 PROJECT ||--o{ SEQUENCE : contains
 PROJECT ||--o{ DATASET_BINDING : authorizes
 SEQUENCE ||--o{ FRAME : includes
 FRAME ||--o{ FRAME_ASSET : maps
 DATASET_BINDING ||--o{ FRAME_ASSET : provides
 LABEL_REF ||--o{ LABEL_VERSION : versions
 SEQUENCE ||--o{ TASK : splits
 TASK ||--o{ ASSIGNMENT : assigns
 USER ||--o{ ASSIGNMENT : takes
 TASK ||--o{ LABEL_REF : tracks
 TASK ||--o{ ISSUE : reviews
 ISSUE ||--o{ MESSAGE : records
 TASK ||--o{ EVENT : logs
 EVENT ||--o{ EVENT_LABEL : details
 LABEL_REF ||--o{ EVENT_LABEL : changes
 TASK ||--o{ SNAPSHOT : freezes
 TASK ||--o{ OPERATION : deduplicates
 LABEL_REF ||--o| BOX_TRACK_META : describes
 LABEL_REF ||--o{ LANE_EDGE : starts
 LABEL_REF ||--o{ LANE_EDGE : ends
 PROJECT ||--o{ BACKGROUND_JOB : runs
```

## Từ điển dữ liệu

Khóa chính mới dùng bigint hoặc UUID theo quy ước từng bảng. Mã công khai của vật là chuỗi ổn định. Dùng thời gian UTC cho sự kiện và số nguyên micro giây cho cảm biến.

| Bảng | Trường chính | Ràng buộc và chỉ mục |
|---|---|---|
| project | id, name, class_version | Phạm vi phân quyền của VAM |
| class_attribute | project_id, class_key, attr_key, name, type, mutable, options, default_value, position, active | Duy nhất theo dự án, lớp và mã. Không xóa dòng, chỉ đặt active về 0. Thêm ở migration V8 |
| project_tag | project_id, tag_key, name, position, active | Tag của cả khung, từ V11. Duy nhất theo dự án và mã, không trùng mã lớp vật thể. Tag có trước khi V12 thêm lớp cùng mã vẫn sửa và nhập gói được. Không xóa dòng, chỉ đặt active bằng 0. Thuộc tính của Tag nằm ở class_attribute, class_key là tag_key |
| dataset_binding | id, project_id, dataset_id, source_version | Liên kết dataset Xtreme1 đã được cấp quyền. Mỗi dataset chỉ gắn vào một dự án |
| frame_asset | sequence_id, idx, sensor_key, binding_id, data_id, file_id, asset_key | Mỗi tài nguyên phân biệt theo đoạn, khung, cảm biến và vai trò tệp. Xác minh data_id thực sự thuộc dataset đã liên kết |
| member | project_id, user_id, role, active | Duy nhất theo bộ ba đầu. Kiểm tra active mỗi yêu cầu |
| sequence | id, project_id, source_key, dataset_version, status, class_version | Duy nhất theo dự án, nguồn và phiên bản. Trong lúc nạp có thể chưa có khung. Chỉ giao khi ready và có ít nhất một khung hợp lệ |
| frame | sequence_id, idx, timestamp_us bigint, pose, calibration_ref, assets | Khóa ghép đoạn và idx, chỉ mục thời gian trong đoạn. Danh sách tệp của khung đọc từ frame_asset, không ghi vào cột assets |
| task | id, sequence_id, kind, first_idx, last_idx, state, rev, box_mode, lease_owner, lease_until, lease_id, session_ref, tab_id, due_on, priority, note | Khoảng đóng, first ≤ last. Chỉ mục trạng thái và đoạn. Trạng thái cancelled và ba cột due_on, priority, note có từ V10 |
| assignment | task_id, user_id, role, from_at, to_at | Mỗi vai hiện hành chỉ một người, mỗi người chỉ một vai gán hoặc duyệt trong việc. Khi đổi người đóng dòng cũ |
| sample, sample_task | project_id, percent, reason, created_by, created_at, stopped_by, stopped_at và sample_id, task_id, picked | Lần bốc việc cho vòng duyệt 2, từ V14. Không có dòng nào thì mọi việc qua hai vòng. Danh sách bốc không bị sửa, dừng chỉ ghi người và lúc dừng |
| label_ref | id, task_id, kind, external_id, track_id, class_key, source, rev, backend_ref, deleted_at | Duy nhất theo task và external_id. Nhiệm vụ lane nhận lane, boundary và hai kiểu mới map_area, map_point. Nhiệm vụ box2d nhận mọi hình vẽ trên ảnh và Tag. Các nhiệm vụ khác yêu cầu label_ref.kind trùng task.kind. Với track, một bản ghi trỏ đến chuỗi khung chính gồm hình học và hai cờ occluded, outside theo [mục 09](../03_Data/09_Du_lieu.md). Trong cùng nhiệm vụ, mỗi vật chỉ có một hình trên mỗi khung và cảm biến. Hai loại nhãn khác nhau có thể cùng tham chiếu mã vật |
| label_version | label_id, rev, payload, asset_key, digest | Mỗi cặp label_id và rev xác định một phiên bản bất biến gồm hình học và cờ hoặc tham chiếu tệp. label_ref trỏ bản hiện hành. Snapshot trỏ đích danh từng bản |
| upload, phần tệp điểm | task_id, frame, object_key, digest, used_at | Tệp điểm đang dùng của mỗi khung là dòng có `used_at` mới nhất, cột frame có từ V12. Không tạo thêm bảng riêng. label_version.asset_key của nhãn điểm trỏ tới tệp của lần lưu đó, theo [mục 09](../03_Data/09_Du_lieu.md#tep-diem). SHA-256 của tệp LiDAR chưa được lưu, Lead và khu A bổ sung khi làm phần xuất |
| box_track_meta | label_id, excluded_frames, rev | Một dòng cho mỗi track hộp, mặc định danh sách trống. Lưu cùng giao dịch với nhãn VAM. Trường rev phải khớp label_ref.rev, không có bộ đếm riêng. Không dùng deleted_at của cả track để xóa một khung |
| track_link | left_task, left_track, right_task, right_track, created_by, created_at, removed_by, removed_at | Từ V15. Hai mã vật ở hai việc kề nhau là cùng một vật. Mỗi vật có tối đa một liên kết còn hiệu lực với mỗi việc kề. Gỡ thì ghi removed_at, không xóa dòng. Không đổi nhãn hay phiên bản nhiệm vụ |
| lane_edge | from_label, to_label, relation | Đã có bảng, chưa có mã đọc ghi. Khóa ghép cả ba. Hai đầu cùng bản đồ, còn hiệu lực. Lưu một chiều successor và suy ra predecessor |
| issue | id, task_id, label_id tùy chọn, anchor, round, state, author, created_at | Giữ vị trí kể cả khi xóa nhãn. Chỉ mục theo task, round và state |
| message | id, issue_id, author, body, created_at | Mỗi phản hồi là một dòng, truy theo issue_id và thời gian |
| event | id, task_id, actor, action, old_state, new_state, reason, at, task_rev, client_op | Chỉ thêm, chỉ mục task và thứ tự sự kiện. Giữ thay đổi trước và sau, tham chiếu đến phiên bản nhãn và client_op để truy người từng sửa và hoàn tác |
| event_label | event_id, label_id, frame, rev, source, active_ms, model_version | Chi tiết theo nhãn và khung cho FR-34. Từ V12 máy chủ nhận nguồn `manual`, `ai`, `ai_edited`, kèm `model_version` cho hai nguồn AI và `active_ms`. Khi một lần lưu chạm nhiều khung của một nhãn, `active_ms` chỉ nằm ở dòng đầu, các dòng sau là 0. Từ V16 để NULL khi chưa đo. Với làn, frame có thể trống. Mỗi khoảng công chỉ tính một lần, giữ nguồn ban đầu qua lịch sử |
| snapshot | id, task_id, rev, manifest_uri, digest, accepted_by, at | Duy nhất theo task và rev. Đóng băng chế độ hiển thị, danh sách khung loại và dữ liệu nguồn của bản đó. Tệp phiên bản riêng, không trỏ đến tệp làm việc có thể thay đổi |
| operation | task_id, actor, client_op, request_digest, result | Duy nhất theo ba trường đầu. Cùng mã khác nội dung trả 409 |
| class, class_mapping | class_version, class_key, name, kinds, position, code, counted và ánh xạ sang classId của từng dataset | Danh mục lớp của VAM, từ V4. `code` và `counted` có từ V12, chỉ dành cho lớp của tệp điểm, theo [mục 09](../03_Data/09_Du_lieu.md#ma-lop). `code` duy nhất trong một phiên bản danh mục. Lớp của mặt nạ hiện chỉ có Vehicle, xem mục 13 |
| upload | task_id, mã tệp tạm, băm, frame, thời điểm | Tệp mặt nạ hoặc tệp điểm tải lên trước khi gắn vào nhãn, từ V5. `frame` có từ V12, chỉ dành cho tệp điểm. Bản hiện tại mới nhận tệp điểm tải lên, chưa gắn vào nhãn được. Tệp không dùng quá 24 giờ được dọn theo từng đợt, mỗi giờ tối đa 500 tệp |
| background_job | id, project_id, owner, kind, state, progress, input_rev, report, error, output_uri | Theo dõi nạp, xuất, AI. Không dùng mã này thay cho dataId hoặc mã nhiệm vụ |

## Ánh xạ từ lưu trữ đến gói xuất

| Trường trong gói | Nguồn và quy tắc |
|---|---|
| `task`, `id` | Mã nhiệm vụ nguồn và `label_ref.external_id`. Tạo ánh xạ khi nhập lại, không ghi đè khóa nội bộ của dự án đích |
| `track`, `class`, `source` | `track_id`, `class_key` và nguồn tạo. Đối chiếu lớp theo đúng phiên bản từ điển. Với làn dùng mã đối tượng thay cho track xe |
| `frame` và mốc thời gian | `frame.idx` cục bộ trong đoạn. Tra thời điểm cảm biến trong metadata của khung, không đổi sang số giây đã làm tròn |
| `data.keyframes` | Đọc hình học thực tế từ backend đã chọn. Không biến hộp nội suy thành mốc khi xuất |
| `data.excluded_frames` | `box_track_meta.excluded_frames` cùng phiên bản với nhãn. Dừng xuất nếu phiên bản lệch |
| Tệp điểm theo khung | Chưa có, khu A làm. Lấy `point_files` đã đóng băng trong bản nghiệm thu. So cặp lớp và instance với các dòng nhãn cùng khung, lệch thì dừng xuất |
| `successors` và `predecessors` | Lưu cạnh thuận một lần, dựng chiều ngược khi xuất và so cả hai khi nhập. Kiểm tra khóa đích sau khi dựng xong toàn bộ bảng đổi mã |
| `neighbors` và `boundaries` | Lưu theo phiên bản hình học của làn, gồm mã đích, phía và phạm vi đỉnh theo mục 15. Biên dùng chung giữ cùng mã |
| `attributes`, `z`, `group` | Nằm trong payload của `label_version`. Khai báo đi cùng danh mục lớp của bản nghiệm thu mới nhất trong gói |
| `box_mode` | Bản chụp nhiệm vụ trong manifest. Giữ nguyên khi nhập dù mặc định hiện tại đã đổi |

## Migration trên Xtreme1

[Quy tắc migration của tag](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/resources/db/migration/README.md) phân biệt hai bước. MySQL khởi tạo V1 và V2 từ `deploy/mysql/migration`. Flyway áp dụng phần tiếp theo từ `backend/src/main/resources/db/migration`. VAM đang dùng V3 đến V16, số kế tiếp là **V17**. Không sửa tệp đã gộp. V13 thêm cột `must_change_password` vào bảng `user`, bằng 1 khi mật khẩu còn là mật khẩu tạm Lead đặt. Chỉ Lead tạo tệp migration và đặt số khi gộp, người khác dán câu lệnh SQL vào mô tả PR. Tệp gộp sau mà số nhỏ hơn tệp đã chạy sẽ làm máy chủ không khởi động.

`V17` là số kế tiếp tại thời điểm viết trang này. Số đúng luôn là số lớn nhất trong thư mục migration của `main` cộng một.

Kiểm tra cả cơ sở dữ liệu vừa khởi tạo và bản sao đã có dữ liệu. So số dataset, người dùng, object trước và sau. Thử lặp khởi động, không tạo bảng hay seed lần hai. MySQL có thể đã áp dụng một phần DDL khi lỗi. Dừng ghi, kiểm tra lịch sử Flyway và phục hồi bản sao nhất quán trước khi chạy lại. Không sửa tệp đã phát hành.

## Ví dụ và thay đổi cấu trúc

Task 12 đang ở phiên bản 8. Nhãn a17 có phiên bản 5 và trỏ tới vật xe-17. Sửa thành công tăng lần lượt lên 9 và 6. Tạo sự kiện với phiên bản nhiệm vụ 9. Mọi lần ghi nhãn đều kiểm tra cả task_rev và base_rev của từng nhãn được thao tác trực tiếp. Kiểm soát các quan hệ phát sinh bằng task_rev trong cùng giao dịch. Khi chuyển bước chỉ dùng task_rev. Một lô sửa hai nhãn làm tăng task_rev một lần và tăng rev của từng nhãn bị sửa một lần.

Khi thêm trường bắt buộc, thử trên bản sao. Thêm trường cho phép rỗng, điền theo lô, kiểm tra số dòng thiếu và mã trùng bằng 0 rồi mới thêm ràng buộc. Chạy đọc lại một mẫu mỗi loại, đối chiếu số sự kiện và bản nghiệm thu. Nếu sai, dừng ghi và quay về phiên bản dữ liệu cùng mã ứng dụng đã sao lưu. Thêm bảng VAM qua migration riêng, giữ nguyên schema gốc khi không có nhu cầu thay đổi.
