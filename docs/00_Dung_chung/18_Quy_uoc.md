# 18 · Quy ước lập trình và tích hợp mã

[Tất cả vai trò](../README.md) · [Thư mục này](README.md)

Năm người cùng sửa một mã nguồn, nên việc chia theo khu, mỗi khu có một người giữ. Lead giao khu và việc. Bản tóm tắt một trang nằm ở [AGENTS.md](../../AGENTS.md), trang này ghi chi tiết.

## Làm một chức năng

1. `git fetch origin`, rồi tạo nhánh từ `origin/main`. Đặt tên theo mã yêu cầu, ví dụ `FR-22-giu-nhap`. Chức năng chưa có mã FR thì dùng mã ý tưởng ở [mục 03](../01_PM_BA/03_Chuc_nang.md), ví dụ `G2-hop-bon-diem`.
2. Đọc tài liệu của khu mình ở bảng dưới. Viết chức năng ở tệp mới, tệp dùng chung chỉ thêm chỗ gọi.
3. Commit ghi mã ở đầu, ví dụ `[FR-22] Giữ nháp khi mất mạng`. Mở PR nháp vào `main` ngay khi có commit đầu. Mỗi PR một chức năng.
4. Tự thử trên máy mình bằng Docker, viết bài thử, chạy các bài liên quan theo [hướng dẫn](../../code/tests/api/README.md).
5. Trước khi xin gộp, lấy `main` mới nhất về nhánh của mình, build và thử lại. Sửa xong thì bỏ trạng thái nháp.
6. Một người khác thử lại theo phần **Cách thử**, Lead kiểm tra cuối cùng rồi gộp. Không ai đẩy thẳng vào `main`.

Máy chung chỉ chạy bản đã gộp và đã thử, do Lead cập nhật. Không thử nhánh riêng trên máy chung.

Các lệnh Git cho một chức năng:

```powershell
git fetch origin
git switch -c G2-hop-bon-diem origin/main
# sửa mã và tự thử, rồi chỉ thêm tệp của mình
git status --short
git add <đường dẫn tệp>
git commit -m "[G2] Vẽ hộp bằng bốn điểm mép"
git push -u origin G2-hop-bon-diem
# trước khi xin gộp
git fetch origin
git merge origin/main
git push
```

<a id="khu"></a>

## Ai sửa tệp nào

Đường dẫn tính từ `code/vam/`, trừ khi ghi đủ từ `code/`. `usecase/vam/` là viết tắt của `backend/src/main/java/ai/basic/x1/usecase/vam/`.

| Khu | Chức năng | Tệp mới của khu | Tệp có sẵn khu này giữ | Đọc trước |
|---|---|---|---|---|
| **A** · 3D Segmentation | Lưu, vẽ, duyệt, xuất nhãn điểm. Tách mặt đường. Theo dõi vật trong đám mây điểm | Trong `frontend/pc-tool/src/vam/points/`, `code/tests/api/kiem_tra_diem.py` | `usecase/vam/VamPointUseCase.java`, `frontend/pc-tool/src/vam/points/` | [09](../03_Data/09_Du_lieu.md#tep-diem), [14](../05_Frontend_3D/14_Editor_3D.md), [08](../02_Backend/08_API.md) việc 15 |
| **B** · HD Map | Đọc bản đồ Waymo, lưu, vẽ, duyệt, xuất bản đồ | Trong `frontend/pc-tool/src/vam/map/`, `code/tools/waymo_ban_do.py`, `code/tests/api/kiem_tra_ban_do.py` | `usecase/vam/VamMapUseCase.java`, `frontend/pc-tool/src/vam/map/` | [15](../06_Geometry_HDMap/15_HDMap.md), [10](../06_Geometry_HDMap/10_Hinh_hoc.md), [08](../02_Backend/08_API.md) việc 16 |
| **C** · 2D và 2D Segmentation | Công cụ vẽ trên ảnh, giữ nháp, chọn nhiều vật, phím tắt, nội suy đa giác và mặt nạ | Tệp mới trong `frontend/shared/` và `frontend/image-tool/src/businessNew/vam/` | `frontend/image-tool/`, `frontend/shared/` trừ `Quality.vue`, `quality.ts` | [13](../04_Frontend_2D/13_Editor_2D.md), [12](../04_Frontend_2D/12_UI_UX.md), [11](../02_Backend/11_Dong_thoi.md) |
| **D** · Dữ liệu và hình học | Nhập nhãn có sẵn của Waymo, COCO, KITTI. Chiếu 3D lên ảnh, tạo nháp giữa 2D và 3D bằng hình học | Tệp đổi định dạng mới trong `code/tools/` và `usecase/vam/` | `code/tools/waymo_sang_xtreme1.py`, phần chiếu lên ảnh trong pc-tool | [09](../03_Data/09_Du_lieu.md), [10](../06_Geometry_HDMap/10_Hinh_hoc.md) |
| **E** · Quản lý và chất lượng | Trang quản lý, QC, thống kê, nguồn nhãn, lấy mẫu vòng 2 | Tệp QC và thống kê mới trong `usecase/vam/` | `frontend/main/src/views/vam/`, `VamQuality*.java`, `VamSampleUseCase.java`, `VamTrackLinkUseCase.java`, `VamTrackMatch.java`, `Quality.vue`, `quality.ts` | [02](../01_PM_BA/02_Nghiep_vu.md), [16](../07_AI_QC/16_Tu_dong_hoa.md), [12](../04_Frontend_2D/12_UI_UX.md) |
| **F** · Hộp 3D | Sửa cả track, vật đứng yên, hướng đầu xe, thước đo | Tệp mới trong `frontend/pc-tool/src/vam/` | `frontend/pc-tool/src/vam/*.ts` và `*.vue`, phần còn lại của `frontend/pc-tool/` | [14](../05_Frontend_3D/14_Editor_3D.md), [10](../06_Geometry_HDMap/10_Hinh_hoc.md) |
| **Khung chung** · Lead | Ghép mã, migration, máy chung | | Các tệp còn lại trong `usecase/vam/`, `adapter/`, migration, `deploy/`, `docker-compose*.yml`, `pom.xml`, `package.json`, `AGENTS.md` | [05](../02_Backend/05_Kien_truc.md), [07](../02_Backend/07_Co_so_du_lieu.md), [08](../02_Backend/08_API.md), [19](../08_DevOps/19_Van_hanh.md) |

Phần AI làm sau cùng, khi sáu khu đã ghép. Dịch vụ mô hình đặt trong thư mục riêng cạnh `model-thu/`.

## Tệp dùng chung

Cần sửa tệp của khu khác thì nhắn người giữ tệp trước. Người giữ tệp sửa giúp, hoặc đồng ý cho thêm vài dòng gọi trong một PR nhỏ.

| Chỗ dễ đụng nhau | Quy tắc |
|---|---|
| `VamLabelUseCase.java`, `VamRequests.java`, `VamTask.java` | Chỉ Lead sửa. Nhãn điểm và bản đồ viết trong `VamPointUseCase` và `VamMapUseCase` |
| `VamPackageUseCase.java`, gói xuất và nhập | Lead giữ. Khu A, B, D viết phần đọc và ghi của mình ở tệp riêng, tệp này chỉ gọi |
| Tệp migration | Chỉ Lead thêm vào `main`. Trong `main` đã có tới **V15**, số kế tiếp là **V16**. Khu khác gửi câu lệnh SQL trong phần mô tả PR, Lead đặt số khi gộp. Đã gộp thì không sửa lại |
| Lớp và mã số lớp | Thêm qua migration. Mã số lớp ghi ở [mục 09](../03_Data/09_Du_lieu.md#ma-lop), không ai tự đặt trong mã |
| `source` của nhãn | Khi lưu chỉ gửi `manual`, `ai` hoặc `ai_edited`, hai loại sau kèm `model_version`. `interpolated` do máy chủ tự tính. Xem [mục 16](../07_AI_QC/16_Tu_dong_hoa.md) |
| `frontend/shared/work.ts` | Khu C giữ. Danh sách `viewOnly` nằm trên một dòng, nên khu A và B mở loại việc của mình ở hai PR khác nhau, PR sau lấy `main` mới trước khi sửa |
| Phím tắt trong `frontend/shared/commands.ts` | Khu C giữ. Mỗi loại việc có bảng phím riêng trong `KEYS`. Khu A thêm bảng `points3d`, khu B thêm bảng `lane`. Phím chung trong `COMMON` giữ nguyên nghĩa ở mọi trang |
| `VamSession.ts`, `VamTools.ts`, `CloudPanel.vue` của pc-tool | Khu F giữ. Khu A và B viết trong `points/` và `map/`, ở đây chỉ thêm chỗ gọi. Khu C báo khu F khi nối phần giữ nháp vào trang 3D |
| `VamRail.vue`, cột công cụ bên trái | Khu C giữ. Khu khác thêm đúng một mục cho công cụ của mình |
| Mẫu API và cấu trúc gói | Đổi thì sửa [mục 08](../02_Backend/08_API.md) hoặc [mục 09](../03_Data/09_Du_lieu.md) trong cùng PR và nhắn các khu dùng tới |
| Thư viện mới | Nhắn Lead và kiểm tra giấy phép theo [mục 20](../08_DevOps/20_Bao_mat.md) trước khi thêm |
| Tài liệu | Mỗi PR sửa tài liệu của chức năng mình, không viết lại cả trang. Bảng hiện trạng ở [mục 03](../01_PM_BA/03_Chuc_nang.md) và [mục 05](../02_Backend/05_Kien_truc.md) do Lead cập nhật sau khi gộp. Bảng bài thử: thêm dòng cạnh bài gần nghĩa nhất, không dồn xuống cuối |

Không đổi định dạng hàng loạt, không đổi tên hoặc dời tệp đang có người làm.

<a id="mo-duong"></a>

## Khu A và B viết tiếp từ đâu

Lớp, mã số lớp, kiểu nhãn, trang tạo việc và chế độ chỉ xem của 3D Segmentation và HD Map đã có trong `main`. Còn thiếu phần lưu, vẽ và xuất.

- **Máy chủ.** `VamPointUseCase` và `VamMapUseCase` cùng theo giao diện `VamLabelPart`. `VamLabelUseCase` lo khóa, phiên bản, chống gửi lặp, lớp, nguồn và ghi lịch sử, rồi gọi các hàm `create`, `change`, `finish`, `read`, `write`. Cần ghi bảng phụ sau khi nhãn đã có mã trong cơ sở dữ liệu thì viết thêm `stored`. Viết xong thì cho `isReady` trả `true`, khi đó việc lưu và gói xuất nhập cùng mở.
- **Bài thử.** `kiem_tra_mo_duong.py` đang đòi máy chủ từ chối hai loại này. Mở loại nào thì sửa phần của loại đó trong cùng PR.
- **Trang vẽ.** `points/index.ts` và `map/index.ts` cùng theo giao diện `VamPart` trong `part.ts`. `VamSession` lo khóa, lưu, gửi lại khi mất mạng. Viết xong thì bỏ loại việc khỏi `viewOnly` trong `frontend/shared/work.ts`. Trước đó việc chỉ mở được để xem.
- **Nạp đoạn.** Trang nạp đoạn mới gửi camera FRONT và chưa gửi `pose`. Khu B cần trường nào thì chốt theo [mục 09](../03_Data/09_Du_lieu.md#khung-nap), khu E sửa `catalogue.ts`.

## Quy ước mã

- Mã VAM đặt trong thư mục `vam`. Chỉ sửa mã Xtreme1 khi không còn cách khác. Giữ text-tool build được.
- JSON của VAM dùng snake_case như [mục 08](../02_Backend/08_API.md). Không đổi cấu hình JSON của cả Spring Boot. Java kiểm tra dữ liệu gửi lên ở controller, quy tắc nghiệp vụ ở use case. TypeScript khai báo kiểu cho phản hồi.
- Mã vật là chuỗi, không ép thành số. Tên trường ghi đơn vị khi dễ nhầm, như `timestamp_us`. Hộp 3D lưu `rotation` theo thứ tự w, x, y, z.
- Chữ trên giao diện và thông báo lỗi viết bằng tiếng Anh. Tài liệu viết bằng tiếng Việt.
- Lỗi có mã cố định theo [mục 08](../02_Backend/08_API.md). Log không chứa token, ảnh, nhãn thật hay dữ liệu cá nhân.
- Mã chép từ nơi khác phải ghi nguồn, phiên bản và giấy phép.

Repo này công khai. Không đưa lên mật khẩu, khóa API, email, địa chỉ máy chung, tài khoản thử, dữ liệu gốc của dataset hay ảnh chụp có dữ liệu đó.

<a id="noi-dung-pr"></a>

## Nội dung PR

| Mục | Ví dụ cho FR-22 |
|---|---|
| Làm gì | Giữ nháp trên máy khi mất mạng ở trang 2D |
| Cách thử | Ngắt mạng, sửa một hộp, đóng tab, nối mạng rồi mở lại |
| Bài đã chạy | TC-26 trên trang 2D, bài `kiem_tra_luu_nhan.py` |
| Ảnh hưởng tới khu khác | Khu F gọi thêm một hàm khi có thay đổi |
| Câu lệnh SQL | Không có. Nếu có thì dán vào đây, Lead đặt số migration |
| Còn thiếu | Trang mặt nạ và 3D |
| Góp ý được xử lý | `Closes #12` nếu sửa xong, `Refs #12` nếu mới sửa một phần. Xem [Góp ý](../Gop_y.md) |

Người xem lại chạy đúng các bước trong **Cách thử**, thử thêm trường hợp sai quyền và mất mạng nếu có lưu dữ liệu. Thay đổi vùng vẽ thì kèm ảnh từ dữ liệu giả lập. Phép tính hình học thì ghi sai số lớn nhất.
