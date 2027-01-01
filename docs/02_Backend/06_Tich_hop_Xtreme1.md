# 06 · Tích hợp mã nguồn Xtreme1

[Mục lục](../README.md)

## Tích hợp Xtreme1 và CVAT theo phần việc

Bản chạy đầu dùng mã Xtreme1. Đối chiếu [mã CVAT](https://github.com/cvat-ai/cvat/tree/v2.87.0) và thử nghiệm E17 của nhóm trên dữ liệu giả. Kết quả E17 thuộc bản thử có sửa đổi. Không mặc định bản CVAT gốc có sẵn khóa và duyệt đúng quy tắc Team 3.

| Phần cần kiểm tra | Cách bổ sung vào Xtreme1 | Bằng chứng đủ để giữ thay đổi |
|---|---|---|
| Giao việc và góp ý | Đối chiếu cách liên kết công việc, frame và issue của CVAT. Thực hiện quy tắc hai vòng bằng nhiệm vụ VAM trong Spring và giao diện Vue | TC-04 đến TC-06, lỗi vòng 2 quay lại đúng người |
| Khóa sau duyệt và chống ghi đè | Dùng các tình huống của E17 làm mẫu thử. Thực hiện kiểm tra quyền, lease và rev trong MySQL của VAM | TC-07, TC-18A, TC-18B qua cả hai trình vẽ |
| Mặt nạ có lỗ | Đã có trong image-tool, mã ở `businessNew/vam/VamMasks.ts` và `VamMask.vue` | TC-14 giữ 96/100 pixel bật đúng vị trí, xuất và nhập vẫn khớp |
| Track, mốc và nội suy | Đối chiếu hành vi theo khung. Duy trì cấu trúc chuẩn ở mục 09. Giữ dấu xóa và quaternion của VAM khi chuyển đổi | TC-12, TC-15 và TC-29, gồm khung 41 đã xóa |
| Điểm 3D và bản đồ | Tiếp tục dùng pc-tool làm vùng nhìn. Tự bổ sung lớp chọn điểm, biên và đồ thị làn khi công cụ chưa đáp ứng | TC-16 giữ chỉ số, TC-17 giữ đúng quan hệ |

**Trước khi chép mã**, ghi chức năng thiếu, đường dẫn nguồn, tag hoặc commit, giấy phép, phụ thuộc, đầu vào, đầu ra và phép thử. Với phần phụ thuộc chặt vào giao diện hoặc backend CVAT, ưu tiên thực hiện hành vi trong Vue và Spring. Nếu lấy mã độc lập, gói qua lớp chuyển đổi, giữ thông báo bản quyền và thử tắt thành phần để so lại luồng gốc. Không gắn toàn bộ canvas hoặc đưa thêm backend chỉ vì một công cụ thiếu. Tới 31/12/2026, phần lớn được viết lại trong Vue và Spring theo hành vi của CVAT. Mã phỏng theo tệp CVAT hiện có ở các ô nhập thuộc tính, ghi trong [danh sách giấy phép](../../code/vam/frontend/THIRD_PARTY_LICENSES.md). Lấy thêm mã thì bổ sung vào tệp này.

## 1. Đi theo một thao tác từ màn hình đến cơ sở dữ liệu

Các liên kết dưới đây trỏ tới tag v0.9.3. Bắt đầu bằng một dataset thử có hai xe cùng khung. Mở bằng giao diện gốc, ghi lại mã dataset, mã dữ liệu và lớp. Dùng bản sao riêng để thử đường lưu VAM.

| Thành phần gốc | Điểm đọc trong mã | Việc cần sửa |
|---|---|---|
| Điều hướng | [Cấu hình Nginx](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/deploy/nginx/conf.d/default.conf) | Từ `frontend/main` mở `/tool/image` hoặc `/tool/pc` theo loại việc. Truyền mã nhiệm vụ. Trình vẽ đọc lại quyền và khung hợp lệ từ server |
| Ảnh | [data.ts](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/frontend/image-tool/src/businessNew/api/data.ts) và [result-save.ts](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/frontend/image-tool/src/businessNew/utils/result-save.ts) | Ở ngữ cảnh VAM, chuyển hình học trước khi gọi `saveData`. Tách thay đổi từng nhãn, giữ cờ, mã vật, phiên bản và dấu xóa |
| LiDAR | [common.ts](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/frontend/pc-tool/src/api/common.ts) và [flow.ts](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/frontend/pc-tool/src/api/flow.ts) | Kiểm tra cả `saveObject` lẫn `saveDataClassification` cùng gọi `/api/annotate/data/save`. Kết nối `submit` với nhiệm vụ VAM. Giữ điều hướng khung và chức năng vẽ hộp |
| Xác thực | [UserController](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/java/ai/basic/x1/adapter/api/controller/UserController.java) và [JwtAuthenticationFilter](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/java/ai/basic/x1/adapter/api/filter/JwtAuthenticationFilter.java) | Dùng danh tính đã xác thực. Bổ sung thành viên theo dự án, phân công và kiểm tra thu hồi phiên. Không nhận vai do trình duyệt tự khai |
| Lưu gốc | [DataAnnotationController](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/java/ai/basic/x1/adapter/api/controller/DataAnnotationController.java), [DataAnnotationObjectUseCase](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/java/ai/basic/x1/usecase/DataAnnotationObjectUseCase.java) | Tách yêu cầu đầy đủ của công cụ gốc khỏi cập nhật từng nhãn của VAM. Kiểm tra mọi dataId trong lô trước khi ghi |
| Phân loại dữ liệu | [DataFlowController](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/java/ai/basic/x1/adapter/api/controller/DataFlowController.java) | Kiểm tra các thao tác đánh dấu hợp lệ, không hợp lệ và nộp. Không để chúng tự chuyển trạng thái nhiệm vụ VAM |

### Mở và đóng trình vẽ theo nhiệm vụ

Phần này ghi cách tích hợp ban đầu, liên kết trỏ tới mã gốc v0.9.3 để đối chiếu. Sửa VAM thì bắt đầu từ `businessNew/pages/vam.ts` của image-tool hoặc `src/pages/vam.ts` của pc-tool. Mở trình vẽ mà thiếu `vamTaskId` thì VAM đưa về **My tasks**.

1. Ở main, kiểm tra dataset đã liên kết. Với nhiệm vụ VAM, mở `/tool/image?vamTaskId=12` hoặc `/tool/pc?vamTaskId=14`. Chọn nhánh này trước khi xin khóa gốc. Tham số trên URL chỉ dùng để tra cứu. Máy chủ xác minh người được giao ở mỗi yêu cầu.
2. Trong pc-tool sửa [execute.ts](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/frontend/pc-tool/src/pages/execute.ts) và [useTool.ts](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/frontend/pc-tool/src/hook/useTool.ts). Ở image-tool sửa [useDataflow.ts](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/frontend/image-tool/src/businessNew/hook/useDataflow.ts). Nhánh VAM đọc danh sách khung từ `GET /tasks/{t}` theo [mục 08](08_API.md), không bắt buộc recordId, không gọi `/data/annotate` hoặc tạo dòng `data_edit`. Nhiệm vụ sai, thiếu quyền hoặc không tải được thì dừng, không rơi về luồng gốc.
3. Xin và gia hạn khóa theo task, không theo dataId. Chỉ người gán đúng bước được xin khóa. Khi thoát, gửi `DELETE /tasks/{t}/lock` với phiên và lease_id hiện tại thay cho `/data/unLock/{id}`. Nếu đóng tab đột ngột, khóa tự hết hạn theo [mục 11](11_Dong_thoi.md). Không nhả khóa của phiên mới bằng mã cũ.
4. Nhánh độc lập ngoài VAM vẫn dùng recordId và luồng gốc. Khi liên kết một dataset đang có người sửa, chờ kết thúc phiên cũ và xác minh không còn tác vụ ghi trước khi chuyển quyền quản lý.

### Phạm vi bảo vệ trên backend

Đối chiếu [DataInfoController](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/java/ai/basic/x1/adapter/api/controller/DataInfoController.java) và [DatasetController](https://github.com/xtreme1-io/xtreme1/blob/v0.9.3/backend/src/main/java/ai/basic/x1/adapter/api/controller/DatasetController.java). Các đường dưới đây tính sau tiền tố `/api`. Xác định tất cả dataset từ tài nguyên thật trước khi xử lý. Với dữ liệu VAM, chặn đường ghi gốc cả khi thiếu vamTaskId. Kiểm quyền ở use case chung và tác vụ nền. Không chỉ ẩn nút.

| Nhóm | Điểm cần rà ở v0.9.3 | Quy tắc khi đã liên kết |
|---|---|---|
| Phiên gốc | `/data/annotate`, `/data/annotateWithModel`, `/data/unLock/{id}`, `/data/unLockByLockRecordIds` | Không tạo, thay hay nhả khóa qua đường gốc |
| Nhãn và trạng thái | `/annotate/data/save`, `/data/flow/submit/{itemId}` và đánh dấu hợp lệ hoặc không hợp lệ | Chỉ ghi theo hợp đồng nhiệm vụ. Chặn cả thao tác phân loại và gửi lô nhiều dataset |
| Nguồn và mô hình | `/data/upload`, `/data/deleteBatch`, `/dataset/delete/{id}`, `/data/split/dataIds`, `/data/split/filter`, `/data/modelAnnotate` và `/data/removeModelDataResult` | Bảo vệ nguồn và ánh xạ khung. Từ chối toàn bộ lô nếu một phần không được phép |
| Đọc và xuất | `/data/generatePresignedUrl`, `/data/export`, `/data/scenarioExport`, đọc danh sách nhãn và tệp | Không để đường gốc cấp liên kết hoặc bản xuất ngoài phạm vi giao việc. Dùng kiểm tra quyền của VAM |

## 2. Hai kiểu lưu có ý nghĩa khác nhau

Đường gốc `POST /api/annotate/data/save` nhận `datasetId` và `dataInfos`. Khi danh sách vật rỗng, controller đưa mã dữ liệu vào tập cần xóa. Khi có danh sách, use case đối chiếu ID cũ và loại bỏ ID không còn trong danh sách gửi lên. Vì vậy gửi mỗi xe vừa sửa có thể làm mất xe khác.

Với nhiệm vụ VAM, đọc và ghi qua [API ở mục 08](08_API.md). Cả hai trình vẽ chỉ gửi thao tác rõ nghĩa. Backend xử lý trong cùng ứng dụng Spring, dùng bảng ở [mục 07](07_Co_so_du_lieu.md). Không gọi tiếp lệnh lưu gốc sau PATCH. Khi mất mạng hoặc gặp lỗi, giữ thay đổi chờ xử lý. Tuyệt đối không tự chuyển sang đường ghi gốc.

| Thử trên bản sao | Kết quả phải đọc lại từ máy thứ hai |
|---|---|
| Hai người mở đồng thời việc 12 và 13 trên dataId 806 | Cả hai lưu được bằng hai khóa riêng, không có dòng data_edit mới. Mở thêm tab cho cùng một việc vẫn chỉ được xem |
| Khung 42 có a17 và a18. Chỉ sửa a17 từ rev 5 | a17 lên 6, nhiệm vụ 8 lên 9. a18 giữ nguyên rev và hình học |
| Xóa riêng một hộp của a17 khi còn mốc khác | Chỉ track a17 có dấu loại tại khung đã xóa. a18 và các camera khác giữ nguyên |
| Gửi lại cùng mã thao tác sau khi mất phản hồi | Trả đúng kết quả lần đầu. Chỉ có một lần tăng phiên bản |
| Dùng đường lưu, nộp hoặc thay nguồn gốc cho dữ liệu thuộc nhiệm vụ VAM | Từ chối theo quyền và trạng thái. Cả bản đang làm và bản nghiệm thu không thay đổi |
| Mở dữ liệu thử độc lập ngoài dự án VAM | Luồng đọc, ghi gốc vẫn chạy theo phân quyền ban đầu |

## 3. Thứ tự ghép mã

**Hiện trạng ngày 31/12/2026.** Bước 1 đến 3 đã xong. Bước 4 đã xong với hộp 3D, chưa làm với điểm và bản đồ. Bước 5 đã chạy bằng kịch bản tự động, còn cần người thật trên hai máy. Phần đã xong bên dưới giữ làm danh sách kiểm tra lại khi ghép mã, không phải việc mới.

1. **Backend và Data** thêm migration cho dự án, nhiệm vụ, ánh xạ khung, khóa và nhãn. Tạo một nhiệm vụ hộp trên ảnh FRONT. Trả phạm vi khung, lớp đã ánh xạ, quyền và phiên bản.
2. **Frontend** giữ màn hình đăng nhập đang có, thêm danh sách “My tasks” trong main. Khi mở trình vẽ, nhận chế độ hiển thị hộp của nhiệm vụ theo [mục 08](08_API.md), lấy dữ liệu của đúng khung và dựng nhãn theo mã ổn định. Nếu không xác minh được nhiệm vụ, ngừng mở thay vì dùng quyền gốc.
3. **Backend** thêm use case ghi trong giao dịch. Khóa hàng nhiệm vụ, đối chiếu quyền và thao tác lặp theo [mục 11](11_Dong_thoi.md), ghi nhãn và sự kiện, trả phiên bản mới. Kiểm tra lại sau khởi động lại.
4. **Frontend 3D và Geometry** nối pc-tool với cùng API. Dùng bộ chuyển đổi riêng cho tâm, kích thước, quaternion và điểm. Lớp HDMap hiển thị theo khung nhưng lưu theo đoạn.
5. **QA** kiểm tra cả đường gốc và đường mới, người ngoài dự án, hai tab, trả bài, xuất và nhập lại. Lưu mã bản build, mã dữ liệu thử, request_id cùng kết quả trước và sau. Không lưu token trong log.

Chỉ đánh dấu hoàn tất khi qua ca tương ứng. Tách nhánh tính năng nếu sửa trình vẽ làm mất khả năng dùng dataset gốc.
