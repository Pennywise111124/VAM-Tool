# 08 · Hợp đồng API

[Mục lục](../README.md)

API VAM là phần mở rộng trong backend Spring Boot của Xtreme1. Mọi đường dẫn trong bảng dưới tính từ `/api/vam/v1`.

**Đã có.** Các đường trong bảng đều chạy được, trừ những dòng ghi “Chưa có”.

**Chưa lưu được.** Nhãn điểm và bản đồ. Máy chủ đã nhận hai loại việc này, danh mục lớp và tệp điểm tạm, nhưng tạo nhãn thì trả 422 “This kind cannot be saved yet”.

**Xác thực.** Dùng `Authorization: Bearer <token>` của phiên Xtreme1. Máy chủ lấy danh tính từ bộ lọc xác thực, sau đó tra thành viên dự án, phân công và trạng thái. Không truyền token qua URL.

## Đường dẫn trên trình duyệt và trong Spring

[Cấu hình Nginx v0.9.3](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/deploy/nginx/conf.d/default.conf) bỏ `/api` trước khi chuyển tới backend. Với cấu hình này, đặt tiền tố controller mới là `/vam/v1`. Nếu trình duyệt đã tự thêm `/api` ở lớp HTTP, chỉ truyền phần còn lại.

| Nguồn | Trình duyệt qua Nginx | Backend Spring |
|---|---|---|
| Có sẵn | POST `/api/user/login` | POST `/user/login` |
| Có sẵn | POST `/api/annotate/data/save` | POST `/annotate/data/save` |
| Của VAM | GET `/api/vam/v1/me` | GET `/vam/v1/me` |
| Của VAM | PATCH `/api/vam/v1/tasks/12/annotations` | PATCH `/vam/v1/tasks/12/annotations` |

Thử bằng tài khoản được giao việc qua cùng cổng Nginx mà nhóm sử dụng. Nếu gặp 404, so URL ngoài, đường dẫn sau rewrite và mapping trong controller. Nếu gặp 401 hoặc 403, kiểm tra phiên và quyền trước khi sửa route.

## Phong bì phản hồi

[CustomResponseWrapper](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/java/ai/basic/x1/adapter/api/controller/CustomResponseWrapper.java) giữ nguyên ApiResult và bọc các đối tượng thông thường. Yêu cầu gửi nguyên JSON. Phản hồi JSON có đúng một lớp `code, message, data`. Ví dụ HTTP 200 dưới đây là phản hồi đầy đủ. Các ví dụ thành công khác chỉ ghi phần `data` nếu không chú thích khác.

```json
{"code":"OK","message":"","data":{"task_id":12,"task_rev":9,"client_op":"op-812","changed":[{"id":"a17","rev":6}]}}
```

**Ngoại lệ khi truyền dữ liệu.** HTTP 204 không có thân, không gọi JSON.parse. Ảnh, mask, PCD và gói tải về phải truyền đúng byte, Content-Type và độ dài. Khi triển khai, loại các phản hồi tệp và 204 khỏi bộ bọc chung, kiểm tra lại mã băm sau tải. Lỗi trước khi gửi tệp vẫn trả JSON.

| Tình huống | HTTP và code VAM | Dữ liệu đi kèm khi được phép |
|---|---|---|
| Chưa đăng nhập, phiên hết hạn | 401 LOGIN_STATUS_TIMEOUT | request_id |
| Sai quyền dự án hoặc vai | 403 FORBIDDEN | request_id, không lộ nội dung dự án |
| Trạng thái không cho phép hoặc trùng mã thao tác khác nội dung | 409 INVALID_STATE hoặc OP_REUSED | task_id, request_id |
| Dữ liệu cũ khi khóa còn hiệu lực | 409 STALE_REV | task_id, current_rev của nhiệm vụ, label_id nếu xác định được |
| Hình học, cờ hoặc tham chiếu không hợp lệ | 422 INVALID_LABEL | trường sai, mã nhãn, khung nếu có |
| Khóa không hợp lệ hoặc nhiệm vụ đã nghiệm thu | 423 LEASE_INVALID hoặc TASK_ACCEPTED | task_id, request_id |

**Backend.** [CustomExceptionHandler](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/java/ai/basic/x1/adapter/api/controller/CustomExceptionHandler.java) trả HTTP 200 cho UsecaseException thông thường. Với VAM, ánh xạ lỗi nghiệp vụ tại biên HTTP sang `ApiException(status, code, message, data)` có status tường minh. Constructor chỉ nhận code cũng mặc định 200. Các mã đã có trong `UsecaseCode`, đổi sang HTTP ở `VamExceptionHandler`. Thêm lỗi mới thì dùng `VamErrors` và viết bài thử cho mã HTTP. Xử lý riêng lỗi DTO sai cấu trúc (400 PARAM_ERROR), lỗi xác thực và phân quyền tại filter. Không đổi hành vi của API gốc ngoài phạm vi VAM.

**Frontend.** Cả ba ứng dụng gọi qua `frontend/shared/vam.ts`: `vam()` cho JSON, `vamUpload()` để tải lên, `vamFile()` để tải tệp, `VamLease` cho khóa. Không viết hàm gọi riêng, không đi qua interceptor cũ của `base.ts`. Đọc HTTP status trước, giữ cả code, message, data và request_id. Chấp nhận 200, 201, 202 khi code là OK. Với 202, theo dõi job đến khi hoàn tất. Với 204, kết thúc ngay. Nếu nhận 200 kèm code khác OK, báo lỗi nghiệp vụ, không đánh dấu đã lưu. Chỉ báo mất mạng khi không nhận phản hồi. Với phản hồi ngoài JSON từ gateway, giữ mã HTTP và hiện lỗi dịch vụ. Thử riêng từng mã trên cả hai trình vẽ.

## Danh mục gọi

Dấu ngoặc nhọn là giá trị thay thế. Các mã t, p, s, i và j lần lượt chỉ nhiệm vụ, dự án, đoạn, lỗi và tiến trình nền.

| Cách gọi | Dữ liệu gửi | Kết quả thành công |
|---|---|---|
| GET /me, POST /auth/logout | Dùng phiên Xtreme1 hiện tại. Đăng nhập qua `POST /api/user/login` ngoài tiền tố VAM | 200 hồ sơ, is_lead và vai theo dự án. Đăng xuất trả 204, thu hồi phiên và khóa của phiên đó |
| GET hoặc POST /projects, GET hoặc POST /projects/{p}/members | Chỉ Lead được tạo, gửi name, class_version. Lead thành quản lý của dự án và có thể giao vai đó cho người khác. Khi thêm thành viên gửi user_id, role. Gửi lại với active=false để thu hồi vai. Dự án luôn phải còn một quản lý | Danh sách được xem hoặc 201 đối tượng mới |
| POST /accounts | Chỉ Lead. username là email, password có chữ và số, dài 8 đến 64. Đây là mật khẩu tạm | 201 user_id và username. Email đã có thì trả 409 |
| POST /api/user/first-password, ngoài tiền tố VAM | Không cần token. username, password là mật khẩu tạm, newPassword theo cùng quy tắc và phải khác mật khẩu tạm | 200 token và user như khi đăng nhập. Với tài khoản chưa đổi, `POST /api/user/login` trả mã PASSWORD_CHANGE_REQUIRED và không cấp token. Hai đường này báo lỗi bằng HTTP 200 kèm mã: USERNAME_AND_PASSWORD_NOT_MATCH, PARAM_ERROR, INVALID_STATE khi tài khoản đã có mật khẩu riêng |
| GET /projects/{p}/classes?class_version={v} | Phiên bản danh mục được giao trong nhiệm vụ | 200 trả class_version, classes gồm key, name, kinds và ánh xạ classId theo dataset. Lớp của tệp điểm có thêm code và counted |
| PUT /projects/{p}/classes/{lớp}/attributes | attributes là danh sách đầy đủ, mỗi phần tử gồm key, name, type, mutable, options, default và active nếu cần. `base` nếu có là danh sách lúc bắt đầu sửa. Chỉ quản lý | 200 danh sách của lớp, 409 nếu danh sách đã khác `base` và không ghi gì, cũng có trong `attributes` khi đọc danh mục lớp |
| PUT /projects/{p}/tags | tags là danh sách đầy đủ theo thứ tự, mỗi phần tử gồm key, name và active nếu cần. `base` như dòng trên. Chỉ quản lý | 200 trả tags. GET /projects/{p}/classes cũng trả tags, tách khỏi classes. Tag vắng mặt bị ẩn, nhãn cũ vẫn giữ. Trùng mã lớp, trùng tên hoặc sai dạng trả 400 PARAM_ERROR. Thuộc tính của Tag gửi qua đường attributes ở trên với mã của Tag |
| POST /projects/{p}/sequences, GET /jobs/{j} | source_key, dataset_version, format là xtreme1 và frames theo [mục 09](../03_Data/09_Du_lieu.md#khung-nap). Mẫu đầy đủ ở `code/tests/api/kiem_tra_du_an.py` | Quản lý nhận 202 và job_id. Khung có điểm và ảnh mà thiếu hiệu chuẩn camera thì trả 400, nêu số khung và tên camera. Trùng dự án, source_key và dataset_version thì trả lại đoạn cũ kèm reused=true, không cập nhật khung. Chủ tiến trình hoặc quản lý xem state, progress, errors |
| GET /sequences/{s}/meta, GET /sequences/{s}/files/{key} | Mã tài nguyên thuộc phần đã giao | 200 thông tin đoạn hoặc tệp, kiểm tra lại quyền trước tải. Đường dẫn kho tệp đã ký của dataset thuộc dự án VAM bị từ chối 403 |
| POST /tasks, POST /tasks/{t}/assign | sequence_id, kind, first_idx, last_idx khi tạo, thêm due_on, priority, note nếu có. annotator, reviewer1, reviewer2, task_rev và client_op khi giao, thêm reason khi đổi người đang giữ việc | Quản lý nhận 201 nhiệm vụ hoặc 200 trạng thái mới. Ba người phải khác nhau và đúng vai. Người đã sửa nhãn không được duyệt việc đó, người đã duyệt vòng 1 không được duyệt vòng 2. Mỗi đoạn chỉ có một việc `lane`, tạo thêm trả 409 INVALID_STATE, kể cả khi việc đó đã hủy |
| GET /tasks?mine=1, GET /tasks/{t}, GET /tasks/{t}/events | cursor và limit cho danh sách, mặc định 50, tối đa 100. Gọi tiếp bằng next_cursor tới khi null | Chi tiết trả project_id, kind, task_rev, class_version, quyền, chủ khóa, box_mode nếu là hộp và frames gồm frame, timestamp_us, cảm biến, data_id và khóa tệp theo phân công. Danh sách của quản lý (không có mine=1) kèm people là người đang giữ từng vai, events kèm actor_name. Danh sách và chi tiết trả due_on, priority, note và progress gồm edited_frames (số khung đã có sửa), objects, saved_at. Chi tiết kèm project_name và source_key |
| POST /tasks/{t}/plan | due_on (YYYY-MM-DD), priority (low, normal, high), note tối đa 2000 ký tự. `only` nêu tên các trường cần ghi, trường khác giữ nguyên. Không có `only` thì ghi cả ba. Bỏ trống due_on hoặc note là xóa, bỏ trống priority là về normal | Quản lý nhận 200. Không tăng task_rev nên người đang gán vẫn lưu được |
| POST /tasks/{t}/cancel, /restore | task_rev, client_op, reason bắt buộc | Quản lý nhận 200 state, task_rev, assignee. Hủy được mọi việc chưa nghiệm thu, nhãn giữ nguyên, người gán và người duyệt không còn thấy trong việc của mình. Khôi phục đưa việc về đúng trạng thái và người giữ trước khi hủy |
| POST hoặc DELETE /tasks/{t}/lock | Gửi tab_id khi xin khóa, thêm lease_id khi gia hạn hoặc nhả | Người gán nhận 200 lease_id, expires_at hoặc 204 |
| GET hoặc PATCH /tasks/{t}/annotations | Không có tham số thì đọc mọi mốc đã lưu. `frame=42` đọc một khung, `interpolated=true` kèm hộp được tính. Ghi theo ví dụ dưới | Nhãn và phiên bản. Mọi thay đổi trong gói cùng thành công hoặc cùng hủy |
| PUT /tasks/{t}/uploads/{key} | Tệp nhị phân và mã khóa | 201 mã tệp tạm. Gắn tệp bằng PATCH sau kiểm tra |
| GET /tasks/{t}/annotations/{mã nhãn}/mask | Thêm rev để đọc bản cũ | 200 tệp PNG của mặt nạ cho người đọc được nhiệm vụ |
| GET /tasks/{t}/points/{khung} | Không có tham số thì đọc tệp đang dùng của khung. Thêm label để đọc tệp của nhãn đó, thêm cả rev để đọc bản cũ | 200 tệp điểm `application/gzip` cho người đọc được nhiệm vụ. 204 khi khung chưa lưu điểm nào. 403 khi khung ngoài việc, việc khác loại hoặc không có nhãn, phiên bản đó. Gửi rev mà thiếu label trả 400 |
| POST /tasks/{t}/submit, /approve, /return, /reopen | Các hậu tố cùng dưới nhiệm vụ. task_rev, client_op. Thêm lease_id khi nộp, reason khi trả, mở lại, hoặc nộp mà còn cảnh báo QC hay khung chưa kiểm được. Trả bài cần ít nhất một lỗi đang mở của vòng đó. Nộp lại cần trả lời hết lỗi đang mở | 200 state, task_rev, assignee. Quyền theo [02 · Quy tắc nghiệp vụ và phân quyền](../01_PM_BA/02_Nghiep_vu.md) |
| GET, POST /projects/{p}/samples | POST gửi percent từ 1 đến 99, task_ids tối đa 1.000, reason bắt buộc | Quản lý xem được mọi lần bốc: sample_id, percent, reason, người và lúc bốc, lúc dừng, tasks gồm task_id, picked, state. Lead đồng thời là quản lý dự án mới bốc được, nhận 201. Trả 409 kèm task_ids nếu có việc của dự án khác, đã tới vòng 2, đã nghiệm thu, đã hủy hoặc từng được bốc, kể cả khi lần bốc đó đã dừng |
| POST /projects/{p}/samples/{s}/stop | Không có | Lead đồng thời là quản lý dự án nhận 200. Việc chưa nghiệm thu của lần bốc đó trở lại hai vòng |
| GET hoặc POST /tasks/{t}/issues | task_rev, client_op, frame, label_id hoặc vị trí, body khi tạo | Danh sách lỗi của mọi vòng kèm round và state, hoặc 201 lỗi mới thuộc vòng hiện tại |
| POST /issues/{i}/answer, /close, /reopen | body, task_rev, client_op. Người gán gửi thêm lease_id khi trả lời | 200 lỗi cập nhật cùng phiên bản nhiệm vụ |
| GET /tasks/{t}/snapshots, GET /tasks/{t}/snapshots/{rev} | Không có | Danh sách bản nghiệm thu gồm rev, thời điểm, băm. Bản cụ thể trả nguyên tệp đã đóng băng |
| GET /tasks/{t}/qc | Không có. Kiểm bản đã lưu, không ghi gì | 200 task_rev đã kiểm, findings gồm code, label_id, track, camera, frame, value, limit, message, và unchecked_frames là các khung thiếu tư thế xe. Luật ở [mục 16](../07_AI_QC/16_Tu_dong_hoa.md) |
| GET /projects/{p}/stats | Không | 200 cho quản lý: số việc theo trạng thái và thời gian thao tác theo loại nhãn và nguồn, xem dưới mục PATCH nhãn |
| **Chưa có.** POST /ai/detect, /ai/sam/predict, /ai/sam/propagate | task_id, frames, input_rev, điểm gợi ý nếu có. Vòng đời của nháp ở [mục 16](../07_AI_QC/16_Tu_dong_hoa.md) | 202 job_id cho tác vụ nền, 200 mặt nạ nháp nếu đồng bộ |
| GET /projects/{p}/track-links, GET /projects/{p}/track-links/pair?left={t}&right={t} | Hai việc cùng loại nhãn, cùng đoạn, việc sau bắt đầu ngay sau khung cuối của việc trước. Chỉ quản lý | 200 danh sách cặp kề nhau, hoặc một cặp gồm vật hai bên, liên kết đã có và gợi ý. Hộp 3D gợi ý khi cách nhau tối đa 2 m sau khi tính bước đi cuối, hình 2D khi độ chồng từ 0,3. Mặt nạ và điểm 3D nối tay |
| POST /projects/{p}/track-links, POST /projects/{p}/track-links/{mã}/remove | left_task, right_task, links gồm left_track và right_track. Gỡ thì không gửi gì | 201 hoặc 200 trả lại cả cặp. Khác lớp, vật không có hoặc đã nối thì trả 409 và không ghi cặp nào. Người gán tách hoặc gộp một vật đã nối thì liên kết theo mã đang giữ phần ở khung sát mép |
| POST /projects/{p}/exports | snapshot_ids cùng một đoạn, mỗi nhiệm vụ một bản. format là vam | Chỉ quản lý. 202 job_id kèm báo cáo. Xem lại tại /jobs/{j}, tải gói tại GET /jobs/{j}/file |
| POST /projects/{p}/imports | Thân là tệp zip, kiểu application/zip, tối đa 200 MB cả trước và sau giải nén, 20.000 tệp. Dự án phải chưa có nhiệm vụ ở đoạn đó | Chỉ quản lý. Mặc định chỉ kiểm tra và trả 200 báo cáo. Đọc cả `errors` và `unsupported`: việc điểm và bản đồ nằm ở `unsupported`, bị bỏ qua mà `valid` vẫn đúng. Trùng mã việc, trùng khung hoặc thiếu khung của việc được nhập thì trả 400 PARAM_ERROR. Thêm confirm=true mới ghi, trả 202 job_id |
| POST /projects/{p}/datasets | dataset_id, source_version, classes gồm class_id của dataset và key của VAM. Lớp không ánh xạ thì không lưu được nhãn | 201, gắn dataset của chính người gọi vào dự án |
| GET /projects/{p}/datasets | Không có | Chỉ quản lý. 200 gồm datasets (lớp, khung, mã tệp, tên tệp, không có liên kết tải) và sequences đã đăng ký. Dùng để lập lại bản kê khung khi trình duyệt đã mất |
| POST /datasets/{d}/open | kind (box2d, mask2d, box3d), bỏ được khi bộ chỉ có một loại; data_id là dữ liệu hoặc series vừa bấm | Ai đăng nhập cũng gọi được với bộ ở trang Datasets. 200 task_id, kind, project_id, frame. Lần đầu máy chủ tạo dự án riêng cho bộ (source_version `datasets-page`), đoạn và việc của người gọi, chưa có người duyệt. Bộ quản lý đã đưa vào dự án: 403. Bộ trống: 409. Bấm một ảnh thì mở việc của người gọi có chứa ảnh đó, chưa có thì tạo việc mới. Nộp khi chưa đủ hai người duyệt: 409 |

## Danh mục lớp cho trình vẽ

Tạo dự án bằng `POST /projects` với `{"name":"VAM thử nghiệm","class_version":"classes-v1"}`. Máy chủ tra phiên bản đã đăng ký, kiểm tra quyền, từ chối nếu phiên bản không tồn tại. Khi giao việc, chốt phiên bản danh mục trong nhiệm vụ. Ví dụ khi mở việc 12 thuộc dự án 3, lấy `GET /projects/3/classes?class_version=classes-v1`. Chỉ hiển thị lớp hỗ trợ kind hiện tại. Ánh xạ phải xét cả dataset và classId. Không tra bằng tên hiển thị.

Ví dụ rút gọn của data khi đọc danh mục. Danh mục thực tế phải có đủ lớp dùng cho dự án.

```json
{"class_version":"classes-v1","classes":[{"key":"vehicle","name":"Vehicle","kinds":["box2d","mask2d","box3d","points3d","polygon2d","polyline2d","points2d","ellipse2d","cuboid2d","tag2d"],"mappings":[{"dataset_id":7,"class_id":31},{"dataset_id":8,"class_id":44}],"code":1,"counted":true},{"key":"lane","name":"Lane center","kinds":["lane","polyline2d","points2d"],"mappings":[]},{"key":"lane_line","name":"Lane line","kinds":["boundary","polyline2d","points2d"],"mappings":[]}]}
```

Lớp bản đồ do VAM quản lý nên không bắt buộc có classId của Xtreme1. Chặn lưu với lớp sai loại hoặc thiếu ánh xạ bắt buộc. Giữ nguyên danh mục của snapshot đã nghiệm thu.

### Khai báo thuộc tính của lớp

Mỗi dự án tự khai báo thuộc tính cho từng lớp bằng `PUT /projects/{p}/classes/{lớp}/attributes`. Năm kiểu lấy theo CVAT: `select`, `radio`, `checkbox`, `number`, `text`. `mutable=true` là thuộc tính được đổi theo khung, `false` là thuộc tính chung của vật. `options` là danh sách lựa chọn với `select` và `radio`, là `min`, `max`, `step` với `number`, để trống với hai kiểu còn lại. Bỏ trống `default` thì lấy lựa chọn đầu, số nhỏ nhất, false hoặc chuỗi rỗng.

```json
{"attributes":[{"key":"mau_xe","name":"Màu xe","type":"select","mutable":false,"options":["Đỏ","Xanh"]},{"key":"den_phanh","name":"Đèn phanh","type":"checkbox","mutable":true}]}
```

Danh sách gửi lên thay cho danh sách cũ. Thuộc tính không còn trong danh sách hoặc có `active=false` bị ẩn khỏi trình vẽ, giá trị đã gán vẫn giữ. Sau khi tạo, không đổi được `type` và `mutable`, chỉ thêm được lựa chọn và chỉ nới rộng được khoảng số. Trái các điều này trả 409 INVALID_STATE. Khai báo sai dạng trả 400 PARAM_ERROR.

### Ghi thuộc tính, thứ tự và nhóm

Cách lưu từng trường theo [mục 09](../03_Data/09_Du_lieu.md#thuoc-tinh). Lệnh `update` có thể chỉ gửi `attributes` hoặc `group` mà không kèm mốc. Mặt nạ nhận `update` với `attributes`, `group`, `z` mà không cần tải lại tệp. `attributes` thay toàn bộ bộ giá trị ở đúng cấp đó. `group=null` là rời nhóm. Mốc không gửi `attributes` hoặc `z` thì giữ giá trị đang có hiệu lực tại khung đó. Khi đổi lớp, máy chủ chỉ giữ các giá trị mà lớp mới cũng nhận. Giá trị sai trả 422 INVALID_LABEL kèm tên trường và khung.

## Nối với các route gốc

`GET /api/user/logged` dùng kiểm tra tài khoản gốc. `GET /api/vam/v1/me` bổ sung các dự án và vai hiệu lực. Đăng xuất ở cả hai đường đều thu hồi phiên phía máy chủ. Không ghi mã phiên thô vào log.

- Trong VAM, `task_id` không phải `dataId`. Tra tập dữ liệu đã giao qua `dataset_binding` và `frame_asset`. `job_id` là mã tiến trình nền để nạp, xuất hoặc chạy AI.
- Đối với việc VAM, đọc và lưu qua `/tasks/{t}/annotations`. Không chuyển nguyên mảng `ops` thành `dataInfos` của API gốc. Bảo đảm việc gửi một thay đổi không xóa phần còn lại của khung. [Mục 06](06_Tich_hop_Xtreme1.md) liệt kê các đường cần đối chiếu.
- Nếu cùng lô có một mã ngoài phạm vi, từ chối toàn bộ trước khi thay đổi dữ liệu. Kiểm tra ràng buộc trên tệp tải lên, import và tác vụ nền kể cả khi không có thao tác giao diện.

## Một thao tác có được ghi hay không?

Máy chủ dùng `task_rev` của nhiệm vụ và `base_rev` của từng nhãn trong yêu cầu. `lease_id` là mã khóa tạm thời của một tab. `client_op` nhận diện một ý định thay đổi. Gửi lại khi mất phản hồi phải giữ cùng mã và nội dung. Một sửa đổi mới luôn cần mã mới.

| Trường hợp | Kết quả | Điều kiểm tra sau phản hồi |
|---|---|---|
| Hết phiên | 401 | Đăng nhập lại, không gửi nháp của tài khoản trước |
| Người duyệt gọi PATCH nhãn | 403 | Không đổi bản, kể cả khi có mã khóa |
| Người gán gửi lại gói đã thành công, còn quyền đọc | 200 với kết quả gốc | Không tăng rev hoặc tạo thêm sự kiện. Cùng mã, khác nội dung trả 409 OP_REUSED |
| Người gán sửa nhiệm vụ đã nghiệm thu | 423 TASK_ACCEPTED | Chỉ quản lý mới mở lại được, qua thao tác khác có lý do |
| Người gán đang ở bước duyệt | 409 INVALID_STATE | Đợi trả bài, không tự chuyển bước |
| Mã khóa hết hạn và phiên bản cũng cũ | 423 LEASE_INVALID | Xin lại khóa và đọc lại dữ liệu trước khi so sánh |
| Khóa còn hiệu lực, task_rev hoặc một base_rev sai | 409 STALE_REV | Hủy cả lô, báo ID bị xung đột nếu xác định được |
| Đủ quyền, đúng khóa và phiên bản nhưng sai hình học | 422 INVALID_LABEL | Báo trường sai và giữ nháp để sửa |

Áp dụng theo thứ tự ở [mục 11](11_Dong_thoi.md). Thao tác duyệt kiểm tra người phụ trách vòng và task_rev, không dùng khóa của người gán. Nộp bài, giao lại hoặc đổi trạng thái rời bước sửa phải thu hồi khóa trong cùng giao dịch.

## Chọn chế độ hiển thị hộp

Khi tạo nhiệm vụ hộp, bỏ trống `box_mode` thì máy chủ dùng `interpolate`, giống Track của CVAT. Gửi `box_mode=manual` nếu muốn tắt nội suy cho nhiệm vụ đó. Nhiệm vụ tạo trước khi đổi mặc định giữ chế độ cũ ở máy chủ. Trang gán nhãn tự chuyển sang `interpolate` khi người gán mở việc và có khóa sửa, vì trang này chỉ dùng một cách hiển thị, giống CVAT. Người chỉ xem không làm đổi chế độ. Đọc chi tiết nhiệm vụ phải trả chế độ thực tế. Khi đổi trên bản đang sửa, dùng `PATCH /tasks/{t}/box-mode` với box_mode, task_rev, lease_id và client_op của người gán, nên xem trước số khung thay đổi khi gọi từ công cụ khác. Ghi lịch sử, tăng task_rev, làm mới các khung bị ảnh hưởng. Không đổi chế độ đã đóng băng trong snapshot. Từ chối chế độ không hỗ trợ thay vì tự bật nội suy.

`GET /tasks/{t}/box-mode` trả chế độ hiện tại và số hộp sẽ được tính (`interpolated_boxes`) để xem trước. Chỉ nhiệm vụ hộp 2D và hộp 3D đổi được chế độ. Đổi sang chính chế độ đang dùng trả 409 INVALID_STATE.

## Ví dụ sửa hộp ở khung 42

`PATCH /api/vam/v1/tasks/12/annotations`. Khóa minh họa chỉ có hiệu lực với phiên đang sửa. Khi cập nhật track, gửi đúng một phần tử `keyframes` cùng hai cờ. Máy chủ ghép theo `frame` và giữ các mốc khác, thuộc tính camera, mã vật và kích thước mặc định. Thiếu một cờ hoặc gửi cả hai cờ true khi ghi trực tiếp trả 422 INVALID_LABEL. Chỉ khi nhập gói mới áp dụng quy tắc chuẩn hóa và cảnh báo ở mục 09. Thao tác này khác với tạo mới, khi đó gửi cả track theo [mục 09](../03_Data/09_Du_lieu.md).

```json
{"client_op":"op-812","lease_id":"l-4","task_rev":8,"ops":[{"op":"update","id":"a17","base_rev":5,"data":{"keyframes":[{"frame":42,"x":100,"y":80,"w":80,"h":60,"occluded":true,"outside":false}]}}]}
```

```json
{"task_id":12,"task_rev":9,"client_op":"op-812","changed":[{"id":"a17","rev":6}]}
```

`create` dùng mã mới, base_rev bằng 0, kèm loại, lớp và mã vật nếu có. `delete` cần mã, base_rev và phạm vi. Hộp dùng frame hoặc track, làn và vạch dùng object. Chặn khi thiếu phạm vi. Không gửi lại cùng client_op cho thao tác khác.

Bỏ trống `track` khi tạo hộp hoặc hình thì nhãn chỉ dùng cho một khung và phải có đúng một mốc. Muốn thêm khung khác, gửi `update` kèm `track` mới trước, trong cùng gói hoặc gói trước đó. Đổi mã của vật đang theo dõi trả 422 INVALID_LABEL.

**Hai ví dụ độc lập.** Cùng bắt đầu sau khi lưu bản 9. Một bản sao dùng thử xóa khung 41, bản còn lại dùng thử trả bài để sửa chiều rộng hộp ở 42. Không thực hiện nối tiếp hai nhánh trên cùng dữ liệu.

## Xóa đúng một khung trong track hộp

Ví dụ dùng bản sao ở chế độ interpolate với hai mốc 40 và 42. Sau lần lưu trên, 41 là hộp được tính, task_rev bằng 9 và rev nhãn bằng 6. Nếu thử ở chế độ manual, phải vẽ và lưu hộp 41 trước, rồi dùng hai phiên bản vừa nhận thay cho 9 và 6. Ví dụ nộp bài bên dưới đi theo nhánh chưa xóa.

```json
{"client_op":"op-813","lease_id":"l-4","task_rev":9,"ops":[{"op":"delete","scope":"frame","frame":41,"id":"a17","base_rev":6}]}
```

```json
{"task_id":12,"task_rev":10,"client_op":"op-813","changed":[{"id":"a17","rev":7,"excluded_frames":[41],"preserved_frames":[]}]}
```

- `scope=frame` cần số khung hợp lệ, có hộp đang hiện hoặc có mốc outside. Máy chủ áp [quy tắc xóa và bảo toàn mốc](../03_Data/09_Du_lieu.md). `preserved_frames` liệt kê những khung lân cận vừa được chốt thêm. Toàn bộ thay đổi tăng phiên bản một lần, lưu bản trước để hoàn tác. Gửi lại cùng client_op trả kết quả cũ.
- `scope=track` không nhận frame và chỉ thực hiện khi người gán xác nhận. Trả 422 nếu thiếu phạm vi, khung trống hoặc cố xóa mốc có hộp cuối cùng bằng scope=frame. Xóa được mốc outside. Khi đó khung này thành `excluded`, còn các khung khác giữa hai mốc liền kề được tính lại nếu đang nội suy: các khung sau hiện lại hộp, các khung trước có thể đổi vị trí. Muốn các khung sau vẫn trống thì gửi kèm lệnh xóa từng khung trong cùng gói, như trình vẽ đang làm khi tách vật.
- `op=remove_keyframe` chỉ bỏ mốc theo quy tắc K, không đánh dấu xóa. `op=restore_frame` gửi `data.keyframes` gồm đúng một mốc mới tại khung đang bị loại. Từ chối update thông thường vào khung bị loại. Không cho tự khôi phục khi chạy AI hay sửa theo lô.
- Khi đọc theo frame, trả `box_mode` và trạng thái `keyframe`, `interpolated`, `unlabeled`, `excluded` hoặc `outside` cho track đang xem. Ba trạng thái cuối không có hộp. Khi đọc trọn track, trả cả các mốc và danh sách loại. Giao diện phải xóa bộ nhớ đệm của khoảng bị ảnh hưởng sau thay đổi.
- Khung `unlabeled` ở chế độ interpolate có thể kèm `reason`: `no_keyframe` khi khung đứng trước mốc đầu, `kind` khi loại hình không được tính, ví dụ thẻ khung. Sau mốc cuối, track giữ hình của mốc đó cho tới mốc outside. Khung thiếu tư thế xe vẫn có hộp 3D, tính trong hệ xe. Thêm `interpolated=true` khi đọc trọn track để nhận thêm danh sách hộp được tính, các hộp này không phải mốc.

## Tạo nhãn ở bốn nhiệm vụ còn lại

Mỗi ví dụ dùng bản sao nhiệm vụ đang gán ở task_rev 2, đã cấp khóa riêng. Sau PATCH thành công, task_rev là 3 và các nhãn mới có rev 1. Các mã khóa chỉ minh họa. Không dùng lại giữa nhiệm vụ. Tất cả PATCH dưới đây gọi `/tasks/{t}/annotations`.

Mỗi phần tử của `ops` có thêm hai trường tùy chọn theo [mục 16](../07_AI_QC/16_Tu_dong_hoa.md). `active_ms` là thời gian thao tác, số nguyên từ 0, đặt ở lệnh đầu của mỗi nhãn. Không gửi thì máy chủ ghi là chưa đo, khác với 0. `model_version` bắt buộc khi `source` là `ai` hoặc `ai_edited`, không được có khi `source` là `manual`. Nhãn `ai` được sửa thì máy chủ đổi nguồn thành `ai_edited` và giữ phiên bản mô hình.

`GET /projects/{p}/stats` cộng `active_ms` theo từng nhãn của các việc đang nghiệm thu. `labels` là số nhãn, `measured` là số nhãn mà mọi lần sửa đều có đo. `median_ms` và `total_ms` chỉ tính trên `measured`, là null khi chưa nhãn nào đo đủ. `discarded` là nhãn đã xóa, `total_ms` ở đó cũng chỉ cộng nhãn đo đủ, là null khi chưa nhãn nào đo đủ.

```json
{"project_id":3,"tasks":{"accepted":2,"review1":1},"groups":[{"kind":"box2d","source":"manual","labels":5,"measured":3,"median_ms":4000,"total_ms":12000}],"discarded":{"labels":1,"unmeasured":0,"total_ms":8000}}
```

### Việc 13 · Tải mặt nạ rồi gắn vào nhãn

1. Gửi `PUT /tasks/13/uploads/m17.png`, `Content-Type: image/png`, `X-VAM-Lease-Id: l-13` và thân là byte PNG nhị phân. Backend kiểm tra phiên, quyền, khóa và tệp PNG một kênh, tối đa 20 MB. Kích thước chỉ được so với ảnh nguồn ở bước PATCH, nên tải lên được chưa chắc đã gắn được. Ví dụ dùng ảnh Waymo, còn đoạn thử tạo bằng `tao_doan_mau.py` là 640×400. HTTP 201 trả data bên dưới. Tải tệp tạm chưa tăng task_rev. Tệp không gắn vào nhãn nào quá 24 giờ thì không gắn được nữa và được dọn theo từng đợt, mỗi giờ tối đa 500 tệp, đổi được bằng `vam.upload.keep-hours`. Kho tệp lỗi thì lượt sau xóa lại.

```json
{"upload_id":"up-13-m17","width":1920,"height":1080,"content_type":"image/png"}
```

2. Gửi PATCH dưới đây. Máy chủ xác minh tệp tạm thuộc đúng người, phiên và nhiệm vụ. Khi lưu thành công, giữ phiên bản tệp bất biến. Gói xuất dùng `assets/m17.png` như mục 09. Nếu lỗi, không tạo nhãn trỏ tới tệp thiếu. Thử lại cùng client_op phải trả kết quả cũ kể cả khi upload_id đã được sử dụng.

```json
{"client_op":"create-13","lease_id":"l-13","task_rev":2,"ops":[{"op":"create","base_rev":0,"id":"m17","kind":"mask2d","frame":42,"class":"vehicle","track":"xe-17","source":"manual","data":{"camera":"FRONT","width":1920,"height":1080,"upload_id":"up-13-m17"}}]}
```

### Việc 14 · Hộp 3D, quaternion theo w, x, y, z

```json
{"client_op":"create-14","lease_id":"l-14","task_rev":2,"ops":[{"op":"create","base_rev":0,"id":"b17","kind":"box3d","class":"vehicle","track":"xe-17","source":"manual","data":{"space":"ego","excluded_frames":[],"size":[4,1.8,1.6],"keyframes":[{"frame":40,"center":[11,1,0.8],"rotation":[1,0,0,0],"occluded":false,"outside":false},{"frame":42,"center":[12,1,0.8],"rotation":[1,0,0,0],"occluded":true,"outside":false},{"frame":43,"occluded":false,"outside":true}]}}]}
```

### Việc 15 · Tệp điểm của khung và mã cá thể

Gửi tệp trước bằng `PUT /tasks/15/uploads/42.label.gz`, `Content-Type: application/gzip`, `X-VAM-Lease-Id: l-15`. Định dạng tệp ở [mục 09](../03_Data/09_Du_lieu.md#tep-diem). Lúc tải lên, máy chủ kiểm tra khung thuộc việc, giải nén được và độ dài chia hết cho 4, rồi trả `upload_id` và `content_type`. Tệp nén tối đa 20 MB, sau giải nén tối đa 5 triệu điểm. Lúc gắn tệp vào nhãn mới so độ dài với số điểm của khung và so khung đã ghi lúc tải lên. Sau đó gửi PATCH, mỗi khung một phần tử trong `point_files`.

```json
{"client_op":"create-15","lease_id":"l-15","task_rev":2,"ops":[{"op":"create","base_rev":0,"id":"p17","kind":"points3d","frame":42,"class":"vehicle","track":"xe-17","source":"manual","data":{"cloud":"c42","instance":17,"point_count":3}}],"point_files":[{"frame":42,"upload_id":"up-15-42"}]}
```

`ops` phải liệt kê đúng các vật có đổi điểm, lớp hoặc bị xóa. Khai thiếu hoặc thừa trả 422 INVALID_LABEL kèm mã nhãn, không ghi gì. Sửa điểm của vật đã có dùng `op=update` với `frame`, `base_rev` và `point_count` mới. Đọc tệp đang dùng bằng `GET /tasks/15/points/42`, thêm `label` và `rev` để lấy tệp của một phiên bản cũ. Tệp đang dùng là tệp được gắn vào nhãn sau cùng của khung, cùng cách xác định với bản nghiệm thu. Khung chưa lưu điểm nào trả 204, `vamFile()` khi đó cho một Blob rỗng. Phần gắn tệp vào nhãn chưa có trong mã, nên trên dữ liệu thật mọi khung vẫn trả 204. `point_files` trong việc khác loại trả 422.

### Việc 16 · Làn và vạch trong cùng một lô

```json
{"client_op":"create-16","lease_id":"l-16","task_rev":2,"ops":[{"op":"create","base_rev":0,"id":"l2","kind":"lane","class":"lane","source":"manual","data":{"space":"world","centerline":[[0,0,0],[10,0,0]],"successors":[],"predecessors":[],"neighbors":[],"boundaries":[{"boundary_id":"M1","side":"left","range":[0,1]}]}},{"op":"create","base_rev":0,"id":"M1","kind":"boundary","class":"lane_line","source":"manual","data":{"space":"world","boundary_type":"broken_white","polyline":[[0,1.8,0],[10,1.8,0]]}}]}
```

Trong ví dụ tạo mới này l2 có biên M1, khác bản l2 chưa gắn biên ở mục 09. Kiểm tra tham chiếu sau khi đọc đủ lô, bất kể thứ tự tạo. Một đối tượng lỗi làm hủy cả lô.

## Xóa làn có liên kết

Dùng bản sao độc lập có A→B→C và A→D. Đầu vào task_rev 4, bốn làn đều ở rev 1. Chỉ gửi base_rev của các đối tượng trực tiếp thao tác. Máy chủ khóa nhiệm vụ, kiểm tra task_rev, tính các đối tượng bị tác động gián tiếp và cập nhật cùng giao dịch theo [mục 15](../06_Geometry_HDMap/15_HDMap.md). Đây là yêu cầu rồi đến data của phản hồi 200.

```json
{"task_rev":4,"lease_id":"l-16","client_op":"op-901","ops":[{"op":"delete","scope":"object","id":"B","base_rev":1}]}
```

```json
{"task_id":16,"task_rev":5,"client_op":"op-901","changed":[{"id":"B","rev":2,"deleted":true},{"id":"A","rev":2},{"id":"C","rev":2}]}
```

D không đổi. Khi thêm cạnh A→C, gửi `op=link`, `id=A`, `base_rev` của A và `to_id=C`. Lệnh gỡ cạnh dùng `op=unlink`. Cả hai đầu tăng rev một lần nếu tập cạnh thay đổi. Đọc lại các mã trong changed trước khi sửa tiếp. Không áp dụng kết quả nếu yêu cầu đã thất bại.

## Lỗi và quyết định của giao diện

Phản hồi đầy đủ khi khóa còn hạn nhưng phiên bản nhiệm vụ đã cũ, HTTP 409.

```json
{"code":"STALE_REV","message":"Dữ liệu trên máy chủ đã đổi","data":{"task_id":12,"current_rev":9,"label_id":"a17","request_id":"req-28"}}
```

| HTTP | Hành động |
|---|---|
| 400 hoặc 422 | Sai cấu trúc hoặc dữ liệu. Chỉ ra trường, giữ bản nháp để sửa |
| 401 hoặc 403 | Đăng nhập lại nếu hết phiên. Nếu thiếu quyền thì dừng ghi và báo quản lý |
| 404 | Tài nguyên không tồn tại. Quay lại danh sách |
| 409 | STALE_REV khi khóa hợp lệ nhưng task_rev hoặc base_rev đã cũ. INVALID_STATE khi bước hoặc điều kiện duyệt chưa hợp lệ. OP_REUSED nếu cùng client_op nhưng khác nội dung. Tải lại để so, không tự ghi đè |
| 423 | LEASE_INVALID nếu khóa sai hoặc hết hạn. TASK_ACCEPTED nếu đã nghiệm thu. Chuyển chỉ đọc |
| 5xx hoặc mất phản hồi | Giữ request_id nếu có. Với thao tác đã có client_op, thử lại đúng nội dung theo [11 · Truy cập đồng thời và toàn vẹn dữ liệu](11_Dong_thoi.md) |

Đối với yêu cầu ghi nhãn mới trên việc đang gán, kiểm tra quyền trước khóa, rồi đến phiên bản. Người chỉ có quyền xem nhận 403. Tab mất khóa nhận 423 kể cả khi dữ liệu cũng cũ. Chỉ so phiên bản khi còn khóa. Xem [TC-18A](../09_QA/22_Test_cases.md#tc-18a) và [TC-18B](../09_QA/22_Test_cases.md#tc-18b).

## Ví dụ giao và chuyển bước

Giả định quản lý đã tạo nhiệm vụ 12 với task_rev bằng 1. Ba mã người dùng dưới đây chỉ là dữ liệu minh họa. Mỗi lần gọi phải dùng phiên bản mới nhất do máy chủ trả về.

| Lần gọi | Nội dung JSON rút gọn | Phản hồi cần kiểm tra |
|---|---|---|
| POST /tasks/12/assign | `{"task_rev":1,"client_op":"as1","annotator":31,"reviewer1":32,"reviewer2":33}` | 200, `annotating`, `annotator` 31, hai người duyệt 32 và 33, task_rev bằng 2 |
| POST /tasks/12/submit sau khi sửa 42 | `{"task_rev":9,"client_op":"s1","lease_id":"l-4"}` | 200, `review1`, người nhận 32, task_rev bằng 10 |
| POST /tasks/12/approve của người 32 khi không có lỗi | `{"task_rev":10,"client_op":"r1"}` | 200, `review2`, người nhận 33, task_rev bằng 11 |
| POST /tasks/12/issues của người 33 | `{"task_rev":11,"client_op":"i7","frame":42,"label_id":"a17","body":"Cạnh phải hộp cắt vào thân xe"}` | 201, lỗi I7 thuộc vòng 2 ở trạng thái `open`, task_rev bằng 12 |
| POST /tasks/12/return | `{"task_rev":12,"client_op":"r2","reason":"Hộp xe quá hẹp ở khung 42"}` | 200, `rework`, người nhận 31, task_rev bằng 13 |

### Theo dõi một lần trả bài tới nghiệm thu

Tiếp tục đúng nhánh trả bài phía trên. Ví dụ này giả định một lần sửa duy nhất giải quyết lỗi I7. Mỗi hàng dùng `client_op` mới. Hai bước nhận và nhả khóa không tăng phiên bản.

| Người thao tác | Hành động | Phiên bản nhiệm vụ | Kết quả |
|---|---|---|---|
| 31 | Xin khóa mới, sửa chiều rộng ở 42 từ 80 lên 84 px | 13 → 14 | `rework`, a17 tăng từ rev 6 lên 7 |
| 31 | Trả lời I7 với khóa mới | 14 → 15 | I7 chuyển thành `answered` |
| 31 | Nộp lại | 15 → 16 | `review1`, thu hồi khóa |
| 32 | Chuyển vòng | 16 → 17 | `review2`, I7 vẫn là `answered` |
| 33 | Thử nghiệm thu ngay | 17 → 17 | Từ chối 409 INVALID_STATE, chưa có bản nghiệm thu |
| 33 | Đóng I7 | 17 → 18 | I7 chuyển thành `closed` |
| 33 | Nghiệm thu | 18 → 19 | `accepted`, đóng băng bản 19 đúng một lần |

Đổi người 33 thành người 31 khi phân công phải bị từ chối trước khi tạo sự kiện. Khi thử mất phản hồi, tách hai tình huống. Gửi lại yêu cầu trả bài với `client_op=r2` ngay sau khi máy chủ ghi bản 13. Với bước nghiệm thu, dùng mã riêng `accept19` và gửi lại đúng yêu cầu đó sau khi ghi bản 19. Mỗi lần gửi lại trả kết quả cũ, không tạo thêm sự kiện hay bản nghiệm thu.
