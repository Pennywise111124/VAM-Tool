# VAM · Tài liệu

VAM phát triển từ Xtreme1 v0.9.3, sửa trực tiếp frontend Vue 3 và backend Spring Boot.

**Các mã dùng trong tài liệu.** FR và NFR là yêu cầu, TC là ca thử. E là phép đo ở Phase 1, K là bước dựng khung VAM, minh chứng của hai loại này nằm ở repo báo cáo của nhóm.

Chức năng nào đã có, chức năng nào còn thiếu: xem [bảng hiện trạng ở mục 03](01_PM_BA/03_Chuc_nang.md#hien-trang).

## Người mới đọc theo thứ tự này

1. [Mục 17](00_Dung_chung/17_Moi_truong.md): dựng VAM trên máy mình và mở được một việc mẫu.
2. [Mục 24](00_Dung_chung/24_Su_dung.md): dùng thử như người gán và người duyệt.
3. [Mục 18](00_Dung_chung/18_Quy_uoc.md): tìm khu của mình, tệp được sửa, tệp phải báo trước.
4. [Mục 04](01_PM_BA/04_Ke_hoach.md): phạm vi và cách ghép phần của mình.
5. Các mục ghi ở cột **Đọc trước** của khu mình trong mục 18.

Không cần đọc hết. Các mục còn lại mở khi cần tra.

<a id="trang-quyet-dinh"></a>

## Khi hai trang nói khác nhau

Mỗi nội dung có một trang quyết định. Trang khác ghi lệch thì làm theo trang ở bảng này và sửa chỗ lệch trong PR của mình. Nếu chính trang quyết định khác với mã đang chạy thì báo Lead.

| Nội dung | Trang quyết định |
|---|---|
| Vai, quyền, các bước duyệt | [02](01_PM_BA/02_Nghiep_vu.md) |
| Yêu cầu FR, NFR, hiện trạng và danh sách ý tưởng | [03](01_PM_BA/03_Chuc_nang.md) |
| Phạm vi và cách ghép | [04](01_PM_BA/04_Ke_hoach.md) |
| Gửi và xử lý góp ý khi dùng thử | [Góp ý](Gop_y.md) |
| Bảng dữ liệu | [07](02_Backend/07_Co_so_du_lieu.md) |
| API và mã lỗi | [08](02_Backend/08_API.md) |
| Dạng lưu nhãn và gói xuất | [09](03_Data/09_Du_lieu.md), riêng bản đồ ở [15](06_Geometry_HDMap/15_HDMap.md) |
| Công thức và hệ tọa độ | [10](06_Geometry_HDMap/10_Hinh_hoc.md) |
| Khóa và phiên bản khi lưu | [11](02_Backend/11_Dong_thoi.md) |
| Ai sửa tệp nào | [18](00_Dung_chung/18_Quy_uoc.md) |
| Nội suy và điều kiện một khung có hộp | [09](03_Data/09_Du_lieu.md) |
| Nguồn nhãn, QC, gợi ý AI | [16](07_AI_QC/16_Tu_dong_hoa.md) |
| Dựng và build | [17](00_Dung_chung/17_Moi_truong.md) |
| Cách chấm và tiêu chí đạt | [21](09_QA/21_Test_plan.md), [22](09_QA/22_Test_cases.md) |

## Toàn bộ tài liệu

Số mục giữ cố định vì mã nguồn và báo cáo dẫn theo số. Mục 25 đã gộp vào mục 23 nên số 25 để trống.

| Nhóm | Tài liệu |
|---|---|
| Dùng chung | [17 · Dựng môi trường](00_Dung_chung/17_Moi_truong.md) · [18 · Quy ước và khu làm việc](00_Dung_chung/18_Quy_uoc.md) · [24 · Hướng dẫn sử dụng](00_Dung_chung/24_Su_dung.md) · [26 · Báo cáo và demo](00_Dung_chung/26_Bao_cao_demo.md) |
| Yêu cầu và kế hoạch | [01 · Yêu cầu và phạm vi](01_PM_BA/01_Yeu_cau.md) · [02 · Nghiệp vụ và phân quyền](01_PM_BA/02_Nghiep_vu.md) · [03 · Chức năng](01_PM_BA/03_Chuc_nang.md) · [04 · Phạm vi và cách ghép](01_PM_BA/04_Ke_hoach.md) |
| Backend | [05 · Kiến trúc](02_Backend/05_Kien_truc.md) · [06 · Tích hợp Xtreme1](02_Backend/06_Tich_hop_Xtreme1.md) · [07 · Cơ sở dữ liệu](02_Backend/07_Co_so_du_lieu.md) · [08 · API](02_Backend/08_API.md) · [11 · Lưu đồng thời](02_Backend/11_Dong_thoi.md) |
| Dữ liệu | [09 · Dữ liệu Waymo và gói nhãn](03_Data/09_Du_lieu.md) |
| Giao diện và 2D | [12 · Màn hình và tương tác](04_Frontend_2D/12_UI_UX.md) · [13 · Gán nhãn 2D](04_Frontend_2D/13_Editor_2D.md) |
| Giao diện 3D | [14 · Hộp 3D và nhãn điểm](05_Frontend_3D/14_Editor_3D.md) |
| Hình học và HD Map | [10 · Hình học](06_Geometry_HDMap/10_Hinh_hoc.md) · [15 · HD Map](06_Geometry_HDMap/15_HDMap.md) |
| AI và QC | [16 · Tự động hóa và QC](07_AI_QC/16_Tu_dong_hoa.md) |
| Vận hành | [19 · Triển khai và vận hành](08_DevOps/19_Van_hanh.md) · [20 · Truy cập, dữ liệu, giấy phép](08_DevOps/20_Bao_mat.md) |
| Kiểm thử | [21 · Kế hoạch kiểm thử](09_QA/21_Test_plan.md) · [22 · 50 ca thử](09_QA/22_Test_cases.md) · [23 · Đo hiệu năng, chất lượng và khảo sát](09_QA/23_Danh_gia.md) · [Phiếu nghiệm thu](09_QA/Mau_nghiem_thu.csv) |

Đổi một yêu cầu thì sửa mục 03, ca thử ở mục 22 và dòng tương ứng trong [phiếu CSV](09_QA/Mau_nghiem_thu.csv) trong cùng PR. Chỉ ghi đạt khi có bằng chứng trên bản đang xét. Sửa xong thì chạy [bài kiểm tra tài liệu](../code/README.md#kiem-tra).
