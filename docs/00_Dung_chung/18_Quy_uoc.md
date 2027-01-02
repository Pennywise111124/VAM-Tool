# 18 · Quy ước lập trình và tích hợp mã

[Mục lục](../README.md)

Mã chia thành sáu khu, mỗi khu có một người giữ. Lead giao khu và việc, một người có thể giữ hơn một khu. Các bước làm một chức năng nằm ở [AGENTS.md](../../AGENTS.md). Trang này ghi ai sửa tệp nào, quy tắc cho tệp dùng chung, quy ước mã và nội dung PR.

<a id="lenh-git"></a>

## Lệnh Git cho một chức năng

```powershell
git fetch origin
git switch -c G2-hop-bon-diem origin/main
# sửa mã và tự thử, rồi chỉ thêm tệp của mình
git status --short
git add -- "code/tests/api/kiem_tra_diem.py"   # thay bằng tệp của mình
git commit -m "[G2] Vẽ hộp bằng bốn điểm mép"
git push -u origin G2-hop-bon-diem
# mở PR nháp trên GitHub
# trước khi xin gộp
git fetch origin
git merge origin/main
# build và thử lại, đạt mới đẩy lên và bỏ trạng thái nháp
git push
```

<a id="khu"></a>

## Ai sửa tệp nào

Đường dẫn tính từ `code/vam/`. Đường dẫn bắt đầu bằng `code/` thì tính từ gốc repo. `usecase/vam/` là viết tắt của `backend/src/main/java/ai/basic/x1/usecase/vam/`, `adapter/` cũng tính từ thư mục `x1/` đó. `AGENTS.md` nằm ở gốc repo.

| Khu | Chức năng | Tệp mới của khu | Tệp có sẵn khu này giữ | Đọc trước |
|---|---|---|---|---|
| **A** · 3D Segmentation | Lưu, vẽ, duyệt, xuất nhãn điểm (FR-16d). Gợi ý cụm điểm từ hộp 3D hoặc khung 2D (FR-30). Tách mặt đường và lọc điểm (FR-37, phần tính toán). Theo dõi vật trong đám mây điểm | Trong `frontend/pc-tool/src/vam/points/`, `code/tests/api/kiem_tra_diem.py` | `usecase/vam/VamPointUseCase.java`, `frontend/pc-tool/src/vam/points/` | [09](../03_Data/09_Du_lieu.md#tep-diem), [14](../05_Frontend_3D/14_Editor_3D.md), [08](../02_Backend/08_API.md) việc 15 |
| **B** · HD Map | Đọc bản đồ Waymo, lưu, vẽ, duyệt, xuất bản đồ (FR-16e, FR-32) | Trong `frontend/pc-tool/src/vam/map/`, `code/tools/waymo_ban_do.py`, `code/tests/api/kiem_tra_ban_do.py` | `usecase/vam/VamMapUseCase.java`, `frontend/pc-tool/src/vam/map/` | [15](../06_Geometry_HDMap/15_HDMap.md), [10](../06_Geometry_HDMap/10_Hinh_hoc.md), [08](../02_Backend/08_API.md) việc 16 |
| **C** · 2D và 2D Segmentation | Công cụ vẽ trên ảnh (FR-16a, FR-16b), giữ nháp (FR-22), phím tắt (FR-33), chọn nhiều vật, nội suy đa giác và mặt nạ | Tệp mới trong `frontend/shared/` và `frontend/image-tool/src/businessNew/vam/` | `frontend/image-tool/`, `frontend/shared/` trừ `Quality.vue`, `quality.ts` | [13](../04_Frontend_2D/13_Editor_2D.md), [12](../04_Frontend_2D/12_UI_UX.md), [11](../02_Backend/11_Dong_thoi.md) |
| **D** · Dữ liệu và hình học | Nhập nhãn gốc của Waymo. Xuất, nhập lại COCO và KITTI, liệt kê trường bị mất (FR-14). Chiếu 3D lên ảnh (FR-18), tạo nháp giữa 2D và 3D bằng hình học (FR-27, FR-31) | Tệp đổi định dạng mới trong `code/tools/` và `usecase/vam/`. Phép chiếu trong `frontend/pc-tool/src/vam/project/` | `code/tools/waymo_sang_xtreme1.py` | [09](../03_Data/09_Du_lieu.md), [10](../06_Geometry_HDMap/10_Hinh_hoc.md) |
| **E** · Quản lý và chất lượng | Trang quản lý, QC (FR-19), nguồn nhãn và thống kê (FR-34), lấy mẫu vòng 2 (FR-11) | Tệp QC và thống kê mới trong `usecase/vam/` | `frontend/main/src/views/vam/`, các tuyến trang VAM trong `frontend/main/src/router/`, `frontend/shared/Quality.vue`, `frontend/shared/quality.ts`. Trong `usecase/vam/`: `VamQuality*.java`, `VamSampleUseCase.java`, `VamTrackLinkUseCase.java`, `VamTrackMatch.java` | [02](../01_PM_BA/02_Nghiep_vu.md), [16](../07_AI_QC/16_Tu_dong_hoa.md), [12](../04_Frontend_2D/12_UI_UX.md) |
| **F** · Hộp 3D | Hộp 3D (FR-16c, FR-23), nội suy và cờ của hộp 3D (FR-24, FR-38), sửa cả track (FR-25, FR-36), chế độ tập trung (FR-35), hạ đáy hộp và nút lọc điểm (FR-37), vật đứng yên, hướng đầu xe, thước đo | Tệp mới trong `frontend/pc-tool/src/vam/` | `frontend/pc-tool/`, trừ ba thư mục `points/`, `map/`, `project/` của khu A, B, D | [14](../05_Frontend_3D/14_Editor_3D.md), [10](../06_Geometry_HDMap/10_Hinh_hoc.md) |
| **Khung chung** · Lead | Ghép mã, migration, máy chung. Quyền, khóa, phiên bản và quy trình duyệt ở máy chủ (FR-01 đến FR-10, FR-20, FR-21). Nội suy ở máy chủ | | Các tệp còn lại trong `usecase/vam/`, mọi controller và DTO trong `adapter/`, migration, `deploy/`, `docker-compose*.yml`, `pom.xml`, mọi `package.json`, `AGENTS.md` | [05](../02_Backend/05_Kien_truc.md), [07](../02_Backend/07_Co_so_du_lieu.md), [08](../02_Backend/08_API.md), [19](../08_DevOps/19_Van_hanh.md) |

Cột “Tệp mới” là nơi khu được tạo tệp, có tệp và thư mục chưa tồn tại. Bài thử Java trong `backend/src/test/` do khu giữ lớp tương ứng sửa. Sửa lỗi ở chức năng đã có thì theo khu giữ tệp.

Chữ A–F ở đây là tên khu, khác với chữ đầu của mã ý tưởng ở [mục 03](../01_PM_BA/03_Chuc_nang.md). Phần AI (FR-26, FR-28, FR-29) làm sau cùng, khi sáu khu đã ghép, và chưa giao cho khu nào. Tới lúc đó Lead giữ `model-thu/` và phần gọi mô hình. Dịch vụ mô hình mới đặt trong thư mục riêng cạnh `model-thu/`.

## Tệp dùng chung

Cần sửa tệp của khu khác thì nhắn người giữ tệp trước. Hai bên thống nhất ai sửa và sửa dòng nào, rồi gộp phần đó bằng một PR nhỏ trước khi làm tiếp.

| Chỗ dễ đụng nhau | Quy tắc |
|---|---|
| `VamLabelUseCase.java`, `VamRequests.java`, `VamTask.java` | Chỉ Lead sửa. Nhãn điểm và bản đồ viết trong `VamPointUseCase` và `VamMapUseCase` |
| `VamPackageUseCase.java`, gói xuất và nhập | Lead giữ. Khu A, B, D viết phần đọc và ghi của mình ở tệp riêng, tệp này chỉ gọi |
| Tệp migration | Chỉ Lead thêm vào `main`. Số kế tiếp ghi ở [mục 07](../02_Backend/07_Co_so_du_lieu.md). Khu khác gửi câu lệnh SQL trong phần mô tả PR, Lead đặt số khi gộp. Đã gộp thì không sửa lại |
| Lớp và mã số lớp | Thêm qua migration. Mã số lớp ghi ở [mục 09](../03_Data/09_Du_lieu.md#ma-lop), không ai tự đặt trong mã |
| `source` của nhãn | Khi lưu chỉ gửi `manual`, `ai` hoặc `ai_edited`, hai loại sau kèm `model_version`. `interpolated` do máy chủ tự tính. Xem [mục 16](../07_AI_QC/16_Tu_dong_hoa.md) |
| `frontend/shared/work.ts` | Khu C giữ. Danh sách `viewOnly` nằm trên một dòng, nên khu A và B mở loại việc của mình ở hai PR khác nhau, PR sau lấy `main` mới trước khi sửa |
| Phím tắt trong `frontend/shared/commands.ts` | Khu C giữ. Khu C làm trước một PR nhỏ mở hai loại `points3d` và `lane`, xem [phần dưới](#mo-duong). Sau đó khu A và B chỉ sửa bảng phím của loại mình. Khi làm đổi phím (FR-33), khu C viết cách tra phím dùng chung, khu F nối các chỗ bắt phím riêng của pc-tool vào đó. Phím chung trong `COMMON` giữ nguyên nghĩa ở mọi trang |
| `VamSession.ts`, `VamTools.ts`, `CloudPanel.vue` của pc-tool | Khu F giữ. Khu A và B viết trong `points/` và `map/`, ở đây chỉ thêm chỗ gọi. Khu D viết phép chiếu trong thư mục `project/`, khu F nối vào trình vẽ |
| Giữ nháp, FR-22 | Khu C viết phần lưu, đọc và xóa nháp trong `frontend/shared/`, dùng chung cho mọi trang vẽ. Chỉ cần mở lại được nháp sau khi có mạng, không cần mở được trang lúc đang mất mạng. Khu F gọi từ trang 3D. Hai khu thống nhất tên hàm và dữ liệu nháp trước khi viết |
| Thời gian thao tác `active_ms`, FR-34 | Đo bằng `WorkClock` trong `frontend/shared/worktime.ts`, trang 2D, mặt nạ và hộp 3D đã gửi. Phần điểm và bản đồ gọi `touch()` khi người gán đổi nhãn, không viết đồng hồ riêng. Khu E tổng hợp và hiển thị. NULL là chưa đo, 0 là đã đo. Lệnh sửa nhiều khung chỉ ghi thời gian ở dòng đầu |
| Mặt đường, FR-37 | Khu A viết hàm tính cao độ nền tại một vị trí, trả về “không xác định” khi thiếu điểm. Khu F dùng kết quả để hạ đáy hộp |
| Lọc điểm theo nền, độ cao, cường độ, FR-37 | Khu A viết hàm trả về các điểm cần ẩn. Khu F giữ nút bật tắt và phần hiển thị chung |
| Dùng nhãn của việc khác loại, FR-27, FR-30, FR-31 | Mỗi việc chỉ đọc được nhãn của chính nó. Lead chốt cách chọn việc nguồn và quyền đọc trước khi các khu viết |
| Gợi ý nhãn điểm, FR-30 | Khu A viết thuật toán gợi ý, lấy hộp 3D từ trình vẽ của khu F và phép chiếu của khu D |
| Bài thử dùng chung trong `code/tests/` | Người đổi hành vi sửa bài thử tương ứng trong cùng PR. `chung.py` do Lead giữ. Thêm hoặc đổi ca TC thì sửa cùng lúc mục 03, mục 22, `Mau_nghiem_thu.csv` và `test_docs.py`, hỏi Lead trước |
| `VamRail.vue`, cột công cụ bên trái | Khu C giữ. Khu khác thêm đúng một mục cho công cụ của mình |
| Mẫu API và cấu trúc gói | Đổi thì sửa [mục 08](../02_Backend/08_API.md) hoặc [mục 09](../03_Data/09_Du_lieu.md) trong cùng PR và nhắn các khu dùng tới |
| Thư viện mới | Nhắn Lead và kiểm tra giấy phép theo [mục 20](../08_DevOps/20_Bao_mat.md) trước khi thêm |
| Tài liệu | Mỗi PR sửa tài liệu của chức năng mình, không viết lại cả trang. Bảng hiện trạng ở [mục 03](../01_PM_BA/03_Chuc_nang.md#hien-trang) chỉ Lead cập nhật sau khi gộp. Bảng bài thử: thêm dòng cạnh bài gần nghĩa nhất, không dồn xuống cuối |

Không đổi định dạng hàng loạt, không đổi tên hoặc dời tệp đang có người làm.

<a id="mo-duong"></a>

## Khu A và B viết tiếp từ đâu

Lớp, mã số lớp, kiểu nhãn, trang tạo việc và chế độ chỉ xem của 3D Segmentation và HD Map đã có trong `main`. Còn thiếu phần lưu, vẽ và xuất.

- **Máy chủ.** `VamPointUseCase` và `VamMapUseCase` cùng theo giao diện `VamLabelPart`. `VamLabelUseCase` lo khóa, phiên bản, chống gửi lặp, lớp, nguồn và ghi lịch sử, rồi gọi các hàm `create`, `change`, `finish`, `read`, `write`. Cần ghi bảng phụ sau khi nhãn đã có mã trong cơ sở dữ liệu thì viết thêm `stored`. `VamPackageUseCase` gọi `write` khi xuất gói. Tệp điểm đang dùng của một khung là tệp được dùng sau cùng trong `vam_upload`, như `VamSnapshotUseCase` đang đọc khi nghiệm thu. Chỉ cho `isReady` trả `true` khi lưu, đọc, xuất và nhập đều đã thử xong trên máy mình. Máy chủ kiểm tra cờ này khi ghi nhãn và khi nhập gói, đường nộp, duyệt và xuất thì không kiểm tra. Vì vậy chưa nộp hay nghiệm thu việc điểm và làn: bản nghiệm thu đó sẽ làm lỗi khi xuất. Chưa xong thì vẫn gộp được từng phần vì máy chủ tiếp tục từ chối lưu.
- **Bài thử.** `kiem_tra_mo_duong.py` đang đòi máy chủ từ chối hai loại này. Mở loại nào thì sửa phần của loại đó trong cùng PR. Sửa cả dữ liệu chuẩn bị, ca từ chối và danh sách `unsupported`, giữ nguyên phần của loại kia. Hai loại nằm chung danh sách này, nên PR sau lấy `main` mới rồi mới sửa.
- **Cột công cụ, phím và trợ giúp.** `VamRail.vue`, `commands.ts` và `VamSettings.vue` đang coi mọi việc LiDAR là hộp 3D. Khu C làm trước một PR nhỏ để các tệp này chọn theo loại việc, khu F truyền loại việc từ `Tool/index.vue` và `VamFrames.vue`. Khu A và B chờ PR này gộp rồi mới thêm công cụ, trong lúc chờ viết phần máy chủ và phép tính.
- **Duyệt.** `CloudPanel.vue` và `Review.vue` đang tìm vật được góp ý trong danh sách hộp. Khu A và B viết cách chọn và tìm lại vật của mình, khu F và C thêm chỗ gọi.
- **Dữ liệu thử.** Trang 3D chỉ hiện lớp đã ánh xạ với dataset. Thử TC-16 cần dataset LiDAR ánh xạ đủ bảy lớp, bộ mẫu ở mục 17 chưa có.
- **Trang vẽ.** `points/index.ts` và `map/index.ts` cùng theo giao diện `VamPart` trong `part.ts`. `VamSession` lo khóa, lưu, gửi lại khi mất mạng. Viết xong thì bỏ loại việc khỏi `viewOnly` trong `frontend/shared/work.ts`. Trước đó việc chỉ mở được để xem.
- **Nạp đoạn.** Trang nạp đoạn mới gửi camera FRONT và chưa gửi `pose`. Khu B, D và E thống nhất các trường cần gửi, gồm `pose`, `shots`, `map_pose_offset` và nhiều camera, theo [mục 09](../03_Data/09_Du_lieu.md#khung-nap). Khu E sửa `catalogue.ts` và `Project.vue`. `Project.vue` đang ghi lại `timestamp_us` theo khoảng cách đều, phải giữ thời điểm gốc khi nguồn đã có.

<a id="quy-uoc-ma"></a>

## Quy ước mã

- Mã VAM đặt trong thư mục `vam`. Chỉ sửa mã Xtreme1 khi không còn cách khác. Giữ text-tool build được.
- JSON của VAM dùng snake_case như [mục 08](../02_Backend/08_API.md). Không đổi cấu hình JSON của cả Spring Boot. Java kiểm tra dữ liệu gửi lên ở controller, quy tắc nghiệp vụ ở use case. TypeScript khai báo kiểu cho phản hồi.
- Mã vật là chuỗi, không ép thành số. Tên trường ghi đơn vị khi dễ nhầm, như `timestamp_us`. Hộp 3D lưu `rotation` theo thứ tự w, x, y, z.
- Lỗi có mã cố định theo [mục 08](../02_Backend/08_API.md). Log không chứa token, ảnh, nhãn thật hay dữ liệu cá nhân.
- Mã chép từ nơi khác phải ghi nguồn, phiên bản và giấy phép.

Repo này công khai, những thứ không được đưa lên ghi ở [AGENTS.md](../../AGENTS.md).

<a id="noi-dung-pr"></a>

## Nội dung PR

Điền ba dòng theo [mẫu PR](../../.github/pull_request_template.md).

| Mục | Nội dung cần ghi | Ví dụ cho FR-22 |
|---|---|---|
| Làm gì | Nêu thay đổi và phạm vi áp dụng. | Giữ bản nháp trên máy khi mất mạng ở trang 2D. |
| Cách thử | Ghi các bước để người khác thử lại, kết quả mong đợi và kết quả đã chạy. Chưa thử thì ghi rõ. | Ngắt mạng, vẽ hộp, đóng tab rồi mở lại khi có mạng. Hộp phải còn. Chưa chạy TC-26. |
| Lưu ý | Ghi phần còn thiếu và ảnh hưởng tới khu khác. Nếu không có, ghi “Không có”. | Chưa hỗ trợ mặt nạ và 3D. Khu F cần gọi thêm một hàm khi nhãn thay đổi. |

Nếu cần đổi cơ sở dữ liệu, dán câu lệnh SQL dưới **Lưu ý** để Lead đặt số migration. Nếu PR xử lý [góp ý](../Gop_y.md), thêm `Closes #12` khi đã sửa xong hoặc `Refs #12` khi mới sửa một phần vào dòng **Làm gì**. Thay `#12` bằng số issue tương ứng.

Người xem lại chạy đúng các bước trong **Cách thử**, thử thêm trường hợp sai quyền và mất mạng nếu có lưu dữ liệu. Thay đổi vùng vẽ thì kèm ảnh từ dữ liệu giả lập. Phép tính hình học thì ghi sai số lớn nhất.
