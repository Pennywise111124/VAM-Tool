# VAM · Tài liệu

VAM phát triển từ Xtreme1 v0.9.3, sửa trực tiếp frontend Vue 3 và backend Spring Boot. Mã E trong các trang là số liệu đo ở Phase 1, mã K là các bước dựng khung. Minh chứng của hai loại mã này nằm ở repo báo cáo của nhóm.

**Hiện trạng ngày 31/12/2026.** Hình 2D, mặt nạ 2D và hộp 3D đã đi hết luồng: giao việc, gán, hai vòng duyệt, nghiệm thu, xuất và nhập lại. QC tự động cho hộp 2D và 3D đã đo trên ba đoạn Waymo và đã qua bài thử máy chủ, chưa đo trên nhãn do nhóm gán. Việc 3D Segmentation và HD Map mới mở được để xem, chưa vẽ và lưu. AI trong việc VAM chưa có. Đích là đủ mọi chức năng ở [mục 03](01_PM_BA/03_Chuc_nang.md).

## Người mới đọc theo thứ tự này

1. [Mục 17](00_Dung_chung/17_Moi_truong.md): dựng VAM trên máy mình và mở được một việc mẫu.
2. [Mục 24](00_Dung_chung/24_Su_dung.md): dùng thử như người gán và người duyệt.
3. [Mục 18](00_Dung_chung/18_Quy_uoc.md): tìm khu của mình, tệp được sửa, tệp phải báo trước.
4. [Mục 04](01_PM_BA/04_Ke_hoach.md): phạm vi và cách ghép phần của mình.
5. Các mục ghi ở cột **Đọc trước** của khu mình trong mục 18.

Không cần đọc hết 26 mục. Phần còn lại mở khi cần tra.

## Khi hai trang nói khác nhau

Mỗi nội dung có một trang quyết định. Thấy trang khác ghi lệch thì theo trang ở bảng này và sửa trang kia trong PR của mình.

| Nội dung | Trang quyết định |
|---|---|
| Vai, quyền, các bước duyệt | [02](01_PM_BA/02_Nghiep_vu.md) |
| Yêu cầu FR, NFR và danh sách ý tưởng | [03](01_PM_BA/03_Chuc_nang.md) |
| Phạm vi và cách ghép | [04](01_PM_BA/04_Ke_hoach.md) |
| Gửi và xử lý góp ý khi dùng thử | [Góp ý](Gop_y.md) |
| Bảng dữ liệu | [07](02_Backend/07_Co_so_du_lieu.md) |
| API và mã lỗi | [08](02_Backend/08_API.md) |
| Dạng lưu nhãn và gói xuất | [09](03_Data/09_Du_lieu.md), riêng bản đồ ở [15](06_Geometry_HDMap/15_HDMap.md) |
| Công thức và hệ tọa độ | [10](06_Geometry_HDMap/10_Hinh_hoc.md) |
| Khóa và phiên bản khi lưu | [11](02_Backend/11_Dong_thoi.md) |
| Ai sửa tệp nào | [18](00_Dung_chung/18_Quy_uoc.md) |
| Cách chấm và tiêu chí đạt | [21](09_QA/21_Test_plan.md), [22](09_QA/22_Test_cases.md) |

## Toàn bộ tài liệu

| Thư mục | Tài liệu |
|---|---|
| [Dùng chung](00_Dung_chung/README.md) | [17 · Dựng môi trường](00_Dung_chung/17_Moi_truong.md) · [18 · Quy ước và khu làm việc](00_Dung_chung/18_Quy_uoc.md) · [24 · Hướng dẫn sử dụng](00_Dung_chung/24_Su_dung.md) · [26 · Báo cáo và demo](00_Dung_chung/26_Bao_cao_demo.md) |
| [Yêu cầu và kế hoạch](01_PM_BA/README.md) | [01 · Yêu cầu và phạm vi](01_PM_BA/01_Yeu_cau.md) · [02 · Nghiệp vụ và phân quyền](01_PM_BA/02_Nghiep_vu.md) · [03 · Chức năng](01_PM_BA/03_Chuc_nang.md) · [04 · Phạm vi và cách ghép](01_PM_BA/04_Ke_hoach.md) |
| [Backend](02_Backend/README.md) | [05 · Kiến trúc](02_Backend/05_Kien_truc.md) · [06 · Tích hợp Xtreme1](02_Backend/06_Tich_hop_Xtreme1.md) · [07 · Cơ sở dữ liệu](02_Backend/07_Co_so_du_lieu.md) · [08 · API](02_Backend/08_API.md) · [11 · Lưu đồng thời](02_Backend/11_Dong_thoi.md) |
| [Dữ liệu](03_Data/README.md) | [09 · Dữ liệu Waymo và gói nhãn](03_Data/09_Du_lieu.md) |
| [Giao diện và 2D](04_Frontend_2D/README.md) | [12 · Màn hình và tương tác](04_Frontend_2D/12_UI_UX.md) · [13 · Gán nhãn 2D](04_Frontend_2D/13_Editor_2D.md) · [Mockup ban đầu](04_Frontend_2D/mockup/VAM_mockup.html) |
| [Giao diện 3D](05_Frontend_3D/README.md) | [14 · Hộp 3D và nhãn điểm](05_Frontend_3D/14_Editor_3D.md) |
| [Hình học và HD Map](06_Geometry_HDMap/README.md) | [10 · Hình học](06_Geometry_HDMap/10_Hinh_hoc.md) · [15 · HD Map](06_Geometry_HDMap/15_HDMap.md) |
| [AI và QC](07_AI_QC/README.md) | [16 · Tự động hóa và QC](07_AI_QC/16_Tu_dong_hoa.md) |
| [Vận hành](08_DevOps/README.md) | [19 · Triển khai và vận hành](08_DevOps/19_Van_hanh.md) · [20 · Truy cập, dữ liệu, giấy phép](08_DevOps/20_Bao_mat.md) |
| [Kiểm thử](09_QA/README.md) | [21 · Kế hoạch kiểm thử](09_QA/21_Test_plan.md) · [22 · 50 ca thử](09_QA/22_Test_cases.md) · [23 · Đo hiệu năng và chất lượng](09_QA/23_Danh_gia.md) · [25 · Khảo sát](09_QA/25_Khao_sat.md) |

Đổi một yêu cầu thì sửa mục 03, ca thử ở mục 22 và dòng tương ứng trong [phiếu CSV](09_QA/Mau_nghiem_thu.csv) trong cùng PR. Chỉ ghi đạt khi có bằng chứng trên bản đang xét.
