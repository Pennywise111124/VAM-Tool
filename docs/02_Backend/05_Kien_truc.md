# 05 · Kiến trúc hệ thống

[Tất cả vai trò](../README.md) · [Thư mục này](README.md)

## Nền tảng đã chốt

Sửa trực tiếp mã nguồn [Xtreme1 v0.9.3](https://github.com/xtreme1-io/xtreme1/tree/v0.9.3). Dùng lại đăng nhập, dataset, ontology, trình vẽ ảnh và công cụ LiDAR kết hợp camera. Phát triển luồng VAM trong cùng frontend Vue và backend Spring Boot. Mọi đường dẫn mã bên dưới tính từ thư mục nguồn Xtreme1. [Mục 17](../00_Dung_chung/17_Moi_truong.md) hướng dẫn lấy đúng phiên bản và build.

**Việc đầu tiên cần chạy được** là mở một nhiệm vụ hộp ảnh từ danh sách việc, sửa một xe, lưu rồi đọc lại trên máy thứ hai. Sau đó ghép khóa, hai vòng duyệt, bản nghiệm thu và xuất. Chạy song song việc xác minh ánh xạ khung của công cụ 3D. Giữ nguyên kiểu dữ liệu và quy tắc ở [09](../03_Data/09_Du_lieu.md) và [10](../06_Geometry_HDMap/10_Hinh_hoc.md) qua mọi trình vẽ.

```mermaid
flowchart TD
  U["Trình duyệt qua mạng riêng"] --> N["Nginx"]
  N --> M["main · dự án, việc, duyệt"]
  N --> I["image-tool · ảnh và mặt nạ"]
  N --> P["pc-tool · hộp, điểm và lớp bản đồ"]
  M --> S["Spring Boot · xác thực và phân quyền"]
  I --> S
  P --> S
  S --> X["Chức năng gốc · tài khoản, dataset, ontology"]
  S --> V["VAM · giao việc, ghi nhãn, duyệt, xuất"]
  X --> D[("MySQL")]
  V --> D
  V --> O["MinIO · tệp có phiên bản"]
  S --> R["Redis · dữ liệu tạm"]
```

## Ai sửa ở đâu?

Bảng này cho biết phần nào của VAM nằm ở đâu. Việc còn lại xem ở [hiện trạng](#hien-trang), người giữ tệp xem ở [mục 18](../00_Dung_chung/18_Quy_uoc.md#khu).

| Nhóm | Giữ từ v0.9.3 | Phần của VAM |
|---|---|---|
| Frontend 2D | `frontend/main`, `frontend/image-tool` | Thêm danh sách việc, vai hiện hành, thanh duyệt, trạng thái lưu và kết nối nhiệm vụ. Kiểm tra mặt nạ có lỗ ở TC-14 |
| Frontend 3D | `frontend/pc-tool`, góc nhìn phụ và công cụ căn hộp | Gắn track vào hộp và khung, giữ hướng 3D đầy đủ. Bổ sung chọn điểm theo chỉ số nguồn, lớp và cá thể |
| Geometry và HDMap | Góc nhìn và hiển thị đám mây điểm | Thêm lớp hiển thị bản đồ trong pc-tool, chuyển world ↔ ego, lưu quan hệ làn theo đoạn |
| Backend | Java 11, Spring Boot 2.6.6, MyBatis-Plus, danh tính người dùng | Viết controller, use case và DAO cho nhiệm vụ VAM, quyền, khóa, phiên bản, góp ý, duyệt và lịch sử |
| Data | Dataset, dữ liệu nguồn, danh mục lớp | Nạp Waymo, lập bảng mã, gắn tệp, lưu theo schema VAM. Xuất từ bản đã duyệt và so sau nhập lại |
| DevOps và QA | Compose, Nginx, MySQL, Redis, MinIO | Build hai image từ mã đã sửa, giới hạn truy cập, thử mất mạng, tải đồng thời và phục hồi trên bản sao |

## Một nguồn nhãn cho mỗi nhiệm vụ

- Xtreme1 quản lý người dùng, dữ liệu đầu vào và danh mục gốc. Một dự án VAM liên kết những dataset được phép dùng. Mỗi đoạn có bảng ánh xạ từ khung, cảm biến đến mã dữ liệu Xtreme1. Không dùng số thứ tự trong danh sách làm mã khung.
- Với nhiệm vụ VAM, bảng `vam_*` trong cùng MySQL giữ trạng thái, nhãn, track, phiên bản và lịch sử. Tệp mask, chỉ số điểm lớn và gói xuất đặt ở MinIO, MySQL lưu khóa phiên bản và mã băm. Đọc, duyệt, xuất đều lấy cùng nguồn này. Redis chỉ hỗ trợ dữ liệu tạm. Quyền, khóa và phiên bản cuối cùng do giao dịch MySQL quyết định.
- Nhãn gốc cần dùng làm đầu vào được nhập một lần có đối chiếu. Không ghi song song nhãn đang làm vào hai kho. Dự án gốc nằm ngoài phạm vi VAM tiếp tục dùng chức năng gốc. Trong phạm vi đã liên kết, chặn đường ghi gốc lên dữ liệu đã giao và kiểm quyền cả khi đọc, sao chép, tải tệp hoặc xuất. [Mục 06](06_Tich_hop_Xtreme1.md) giải thích lý do.
- Khi mở lại một việc đã duyệt, giữ bản cũ, lập bản làm việc mới và ghi lý do. Mọi tác vụ nền mang phiên bản đầu vào. Nếu phiên bản thay đổi, trả gợi ý về trạng thái cần kiểm tra.

<a id="hien-trang"></a>

## Hiện trạng ngày 31/12/2026

| Phần | Đã chạy | Chưa có |
|---|---|---|
| main | Dự án, tài khoản, thành viên, tạo và theo dõi việc, việc của tôi, duyệt, xuất gói | Trang nhập gói, thống kê thời gian |
| image-tool | Hộp và các hình 2D, mặt nạ, Tag, track, nội suy hộp | Nội suy hình khác, gợi ý AI |
| pc-tool | Hộp 3D tự khít, ba góc nhìn, track, nội suy, chiếu lên ảnh | Nhãn điểm, lớp bản đồ, chiếu bù chuyển động |
| Backend `vam` | Quyền, khóa, phiên bản, hai vòng duyệt, bản nghiệm thu, gói xuất và nhập của hộp 2D, mặt nạ, hộp 3D, QC của hộp, lấy mẫu vòng 2, nối track giữa hai việc | Lưu điểm và làn, AI, thống kê thời gian |

## Tích hợp phần thiếu từ CVAT

Xtreme1 là lõi duy nhất. Track, mốc, thuộc tính, thứ tự, nhóm và cách lọc đã làm theo hành vi của CVAT. Chỉ bổ sung thành phần sau khi so chức năng bằng cùng một mẫu. Không cần thêm máy chủ CVAT, đồng bộ người dùng hoặc viết hai lần mỗi khi lưu. Phân biệt mã gốc, phần thử nghiệm Team 3 và phần mới của VAM theo [mục 06](06_Tich_hop_Xtreme1.md).

Luồng kiểm chứng bắt đầu từ đăng nhập Xtreme1, chọn việc VAM, sửa nhãn trong trình vẽ sẵn có, lưu qua Spring và kiểm tra lại từ máy thứ hai. Luồng này đã chạy trên một máy, còn cần thử trên hai máy tính. Chạy lại luồng sau mỗi lần ghép chức năng mới.

## Bằng chứng và giới hạn

Phép thử E15 đo thời gian mở một khung với cache có sẵn, trung vị 620 ms sau 5 lần. Một xe có IoU mặt bằng 0,91 và IoU 3D 0,78. Lần thử chọn Discard nên chưa kiểm tra lưu. E07 chưa tìm thấy phân công theo vai ở bản nhóm chạy. Vì vậy cần kiểm tra trực tiếp luồng dự án, hai vòng duyệt và quyền máy chủ.

Bằng chứng bàn giao gồm mã bản build, bản ghi đọc lại trên hai máy, nhật ký các lần chuyển bước, bản xuất thử và [phiếu nghiệm thu](../09_QA/Mau_nghiem_thu.csv). Đánh giá lại NFR trên bản đã ghép đầy đủ.
