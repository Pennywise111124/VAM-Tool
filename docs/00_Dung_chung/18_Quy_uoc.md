# 18 · Quy ước lập trình và tích hợp mã

[Tất cả vai trò](../README.md) · [Thư mục này](README.md)

Năm người cùng sửa một mã nguồn, nên mỗi người có một khu riêng. Lead giao khu và việc cho từng người theo ngày.

## Làm một chức năng

1. `git fetch origin`, rồi tạo nhánh từ `origin/main`. Đặt tên theo mã yêu cầu, ví dụ `FR-22-tu-luu`. Chức năng chưa có mã FR thì dùng mã ý tưởng ở [mục 03](../01_PM_BA/03_Chuc_nang.md), ví dụ `G2-hop-bon-diem`.
2. Đọc tài liệu của khu mình ở bảng dưới. Viết chức năng ở tệp mới, tệp dùng chung chỉ thêm chỗ gọi.
3. Mở PR nháp vào `main` ngay khi có commit đầu. Mỗi PR một chức năng.
4. Tự thử trên máy mình, viết bài thử, chạy các bài liên quan theo [hướng dẫn](../../code/README.md).
5. Một người khác thử lại, Lead kiểm tra cuối cùng rồi gộp. Không ai đẩy thẳng vào `main`.

Trước khi xin gộp, lấy `main` mới nhất về nhánh của mình và thử lại.

<a id="khu"></a>

## Ai sửa tệp nào

Đường dẫn tính từ `code/vam/`, trừ khi ghi đủ từ `code/`. `usecase/vam/` là viết tắt của `backend/src/main/java/ai/basic/x1/usecase/vam/`.

| Khu | Chức năng | Tệp mới của khu | Tệp có sẵn khu này giữ | Đọc trước |
|---|---|---|---|---|
| **A** · Điểm 3D | Lưu, vẽ, duyệt, xuất nhãn điểm. Tách mặt đường. Theo dõi vật trong đám mây điểm | `usecase/vam/VamPointFile.java`, `VamPointUseCase.java`, `frontend/pc-tool/src/vam/points/`, `code/tests/api/kiem_tra_diem.py` | Không có | [09](../03_Data/09_Du_lieu.md#tep-diem), [14](../05_Frontend_3D/14_Editor_3D.md), [08](../02_Backend/08_API.md) việc 15 |
| **B** · HD Map và hình học | Nạp, vẽ, duyệt, xuất bản đồ. Chiếu 3D lên ảnh. KITTI | `usecase/vam/VamMapUseCase.java`, `frontend/pc-tool/src/vam/map/`, `code/tools/waymo_ban_do.py`, `code/tests/api/kiem_tra_ban_do.py` | Phần chiếu lên ảnh trong pc-tool, `code/tools/waymo_sang_xtreme1.py` | [15](../06_Geometry_HDMap/15_HDMap.md), [10](../06_Geometry_HDMap/10_Hinh_hoc.md), [08](../02_Backend/08_API.md) việc 16 |
| **C** · Tăng tốc gán tay | Tự lưu, giữ nháp. Sửa cả track. Phím tắt. Công cụ vẽ 2D | `frontend/shared/autosave.ts` | `frontend/image-tool/src/businessNew/vam/`, `frontend/pc-tool/src/vam/*.ts` và `*.vue`, `frontend/shared/` | [11](../02_Backend/11_Dong_thoi.md), [13](../04_Frontend_2D/13_Editor_2D.md), [12](../04_Frontend_2D/12_UI_UX.md) |
| **D** · Dữ liệu và AI | Máy chung, sao lưu. COCO. SAM, nháp AI | `model-sam/`, tệp AI và tệp đổi định dạng mới trong `usecase/vam/` | `model-thu/`, `deploy/`, `docker-compose*.yml` | [16](../07_AI_QC/16_Tu_dong_hoa.md), [19](../08_DevOps/19_Van_hanh.md), [09](../03_Data/09_Du_lieu.md) |
| **E** · Khung chung, QC | Ghép mã, QC, nguồn nhãn, thống kê, trang quản lý | Tệp QC và thống kê mới trong `usecase/vam/` | Các tệp có sẵn trong `usecase/vam/`, `adapter/`, migration, `frontend/main/src/views/vam/`, `pom.xml`, `package.json` | [05](../02_Backend/05_Kien_truc.md), [07](../02_Backend/07_Co_so_du_lieu.md), [08](../02_Backend/08_API.md) |

## Tệp dùng chung

Cần sửa tệp của khu khác thì nhắn người giữ tệp trước. Người giữ tệp sửa giúp, hoặc đồng ý cho thêm vài dòng gọi trong một PR nhỏ.

| Chỗ dễ đụng nhau | Quy tắc |
|---|---|
| `VamLabelUseCase.java`, `VamRequests.java` | Chỉ khu E sửa. Nhãn điểm và bản đồ được chuyển sang `VamPointUseCase` và `VamMapUseCase` |
| `VamPackageUseCase.java`, gói xuất và nhập | Khu E giữ. Khu A, B, D viết phần đọc và ghi của mình ở tệp riêng, tệp này chỉ gọi |
| Tệp migration | Chỉ khu E thêm vào `main`, số kế tiếp là **V13**. Khu khác gửi câu lệnh SQL trong PR và để tên tệp không có số. Đã gộp thì không sửa lại |
| Lớp và mã số lớp | Thêm qua migration của khu E. Mã số lớp ghi ở [mục 09](../03_Data/09_Du_lieu.md#tep-diem), không ai tự đặt trong mã |
| `source` của nhãn | Chỉ dùng `manual`, `interpolated`, `ai`, `ai_edited` theo [mục 16](../07_AI_QC/16_Tu_dong_hoa.md) |
| Phím tắt trong `frontend/shared/commands.ts` | Mỗi loại việc có bảng phím riêng trong `KEYS`. Khu A thêm bảng `points3d`, khu B thêm bảng `lane`. Phím chung trong `COMMON` giữ nguyên nghĩa ở mọi trang |
| `VamSession.ts`, `VamTools.ts`, `CloudPanel.vue` của pc-tool | Khu C giữ. Khu A và B viết trong `points/` và `map/`, ở đây chỉ thêm chỗ gọi |
| `VamRail.vue`, cột công cụ bên trái | Khu C giữ. Khu khác thêm đúng một mục cho công cụ của mình |
| Mẫu API và cấu trúc gói | Đổi thì sửa [mục 08](../02_Backend/08_API.md) hoặc [mục 09](../03_Data/09_Du_lieu.md) trong cùng PR và nhắn các khu dùng tới |
| Thư viện mới | Nhắn khu E và kiểm tra giấy phép theo [mục 20](../08_DevOps/20_Bao_mat.md) trước khi thêm |

Không đổi định dạng hàng loạt, không đổi tên hoặc dời tệp đang có người làm.

<a id="mo-duong"></a>

## PR mở đường, gộp trước tiên trong ngày 31/12

Khu E gộp PR này trước, vì mã cũ chặn nhãn điểm, bản đồ và AI ở những chỗ dưới đây. PR đã mở mọi chỗ, trừ dòng cuối về trang nạp đoạn.

**Khu A và B viết tiếp ở đâu.**

- Máy chủ. `VamPointUseCase` và `VamMapUseCase` cùng theo giao diện `VamLabelPart`. `VamLabelUseCase` lo khóa, phiên bản, chống gửi lặp, lớp, nguồn và ghi lịch sử, rồi gọi các hàm `create`, `change`, `finish`, `read`, `write`. Viết xong thì cho `isReady` trả `true`, khi đó việc lưu và gói xuất nhập cùng mở.
- Trang vẽ. `points/index.ts` và `map/index.ts` cùng theo giao diện `VamPart` trong `part.ts`. `VamSession` lo khóa, lưu, gửi lại khi mất mạng. Viết xong thì bỏ loại việc khỏi `viewOnly` trong `frontend/shared/work.ts`. Trước đó việc mở được ở chế độ chỉ xem.

| Chỗ đang chặn | Cách mở |
|---|---|
| Danh mục có sáu lớp, chỉ `vehicle` gán được điểm. Cột `kind` của `vam_label_ref` chưa có kiểu bản đồ mới | Migration V12 thêm lớp, mã số lớp ở [mục 09](../03_Data/09_Du_lieu.md#ma-lop) và hai kiểu `map_area`, `map_point` ở [mục 15](../06_Geometry_HDMap/15_HDMap.md#kieu-moi). Chỉ thêm vào `classes-v1`. Sửa bài `kiem_tra_du_an.py` đang đòi đúng sáu lớp |
| `VamRequests.java` thiếu trường | Thêm `point_files` cho lần lưu, `to_id` cho nối làn, `model_version` và `active_ms` cho FR-34. `point_files` phải nằm trong nội dung so trùng `client_op` |
| `VamLabelUseCase.create` báo “This kind cannot be saved yet” | Chuyển `points3d` sang `VamPointUseCase`, các kiểu của việc `lane` sang `VamMapUseCase`. Khóa, phiên bản, chống gửi lặp vẫn ở một chỗ |
| `VamTask.takes` chỉ nhận kiểu trùng tên việc, lớp nào cũng đòi ánh xạ dataset | Việc `lane` nhận `lane`, `boundary`, `map_area`, `map_point`. Lớp bản đồ không cần ánh xạ |
| Máy chủ chỉ nhận `source=manual` khi tạo nhãn | Nhận thêm `ai`, `ai_edited` kèm `model_version` |
| Tải tệp tạm chỉ nhận PNG | Nhận thêm `application/gzip` cho việc `points3d` |
| `Project.vue`, `names.ts`, `frontend/shared/work.ts`, `VamSession.ts` của pc-tool chỉ mở ba loại việc | Thêm `points3d` và `lane`, cùng mở bằng pc-tool |
| Chưa chặn việc `lane` thứ hai trên một đoạn | Kiểm tra ở hàm dùng chung cho tạo việc và nhập gói. Việc đã hủy vẫn được tính, muốn dùng lại thì khôi phục |
| `VamPackageUseCase.java` bỏ qua hai loại việc mới, từ chối đường dẫn `assets/points/{task}/{frame}.label.gz` | Mở đường dẫn, gọi phần đọc và ghi của khu A, B. Chỉ việc hộp mới cần `box_mode` |
| Trang nạp đoạn chỉ gửi camera FRONT, không gửi `pose` | Khu B chốt trường theo [mục 09](../03_Data/09_Du_lieu.md#khung-nap), khu E sửa `catalogue.ts` sau khi trường đã chốt |

## Quy ước mã

- Mã VAM đặt trong thư mục `vam`. Chỉ sửa mã Xtreme1 khi không còn cách khác. Giữ text-tool build được.
- JSON của VAM dùng snake_case như [mục 08](../02_Backend/08_API.md). Không đổi cấu hình JSON của cả Spring Boot. Java kiểm tra dữ liệu gửi lên ở controller, quy tắc nghiệp vụ ở use case. TypeScript khai báo kiểu cho phản hồi.
- Mã vật là chuỗi, không ép thành số. Tên trường ghi đơn vị khi dễ nhầm, như `timestamp_us`. Hộp 3D lưu `rotation` theo thứ tự w, x, y, z.
- Chữ trên giao diện và thông báo lỗi viết bằng tiếng Anh. Tài liệu viết bằng tiếng Việt.
- Lỗi có mã cố định theo [mục 08](../02_Backend/08_API.md). Log không chứa token, ảnh, nhãn thật hay dữ liệu cá nhân.
- Mã chép từ nơi khác phải ghi nguồn, phiên bản và giấy phép.

Repo này công khai. Không đưa lên mật khẩu, khóa API, địa chỉ máy chung, tài khoản thử, dữ liệu gốc của dataset hay ảnh chụp có dữ liệu đó.

## Nội dung PR

| Mục | Ví dụ cho FR-22 |
|---|---|
| Làm gì | Tự lưu trang 2D sau khi dừng thao tác |
| Cách thử | Sửa một hộp, không bấm Save, tải lại trang |
| Bài đã chạy | TC-26 trên trang 2D, bài `kiem_tra_luu_nhan.py` |
| Ảnh hưởng tới khu khác | Khu A, B gọi thêm một hàm khi có thay đổi |
| Còn thiếu | Trang mặt nạ và 3D |

Người xem lại chạy đúng các bước trong **Cách thử**, thử thêm trường hợp sai quyền và mất mạng nếu có lưu dữ liệu. Thay đổi vùng vẽ thì kèm ảnh từ dữ liệu giả lập. Phép tính hình học thì ghi sai số lớn nhất.
