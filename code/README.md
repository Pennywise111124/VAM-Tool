# Mã nguồn và công cụ VAM

Repo [VAM-Tool](https://github.com/Pennywise111124/VAM-Tool) chứa ứng dụng và tài liệu. Ứng dụng nằm trong [code/vam](vam/README.md), các bài kiểm tra trong [code/tests](tests/). Xem [dựng nguồn](../docs/00_Dung_chung/17_Moi_truong.md), [kiến trúc](../docs/02_Backend/05_Kien_truc.md) và [quy ước PR](../docs/00_Dung_chung/18_Quy_uoc.md).

## Cấu trúc mã nguồn

```text
code/
├── README.md                 Hướng dẫn của Team 3
├── tests/
│   ├── test_docs.py          Kiểm tra tài liệu và các ví dụ
│   ├── test_vam.py           Kiểm tra tên và nhận diện VAM trong mã
│   ├── api/                  Kiểm tra API trên bản đang chạy
│   ├── giao_dien/            Kiểm tra phần tính toán của giao diện, không cần trình duyệt
│   └── qc/                   Đo độ bắt lỗi và báo nhầm của QC
├── tools/
│   ├── sao_luu.py            Sao lưu, kiểm tra và khôi phục cơ sở dữ liệu cùng kho tệp
│   └── waymo_sang_xtreme1.py Đổi một đoạn Waymo v2 sang gói nạp, đo sai số chiếu hộp lên ảnh
└── vam/                      Ứng dụng VAM từ Xtreme1 v0.9.3
    ├── backend/              Spring Boot, API và kiểm thử backend
    ├── frontend/
    │   ├── main/             Trang quản lý và mở nhiệm vụ
    │   ├── image-tool/       Trình gán nhãn ảnh
    │   ├── pc-tool/          Trình gán nhãn LiDAR
    │   ├── shared/           Hàm gọi API, khóa và mặt nạ VAM, dùng chung
    │   └── text-tool/        Giữ để build theo nguồn gốc
    ├── deploy/               Cấu hình Nginx và khởi tạo MySQL
    ├── model-thu/            Dịch vụ mô hình để thử khi không có GPU
    ├── docker-compose.yml    Cấu hình chung
    ├── .env.example          Các mật khẩu phải tự đặt trước khi chạy
    ├── docker-compose.model-thu.yml  Bật thêm model-thu
    ├── LICENSE.txt           Giấy phép gốc
    └── README.md             Hướng dẫn ứng dụng và nguồn gốc
```

Dùng `vam` cho thư mục và tên kỹ thuật mới, `VAM` cho tên sản phẩm trên giao diện. Xem [quy trình đổi tên](../docs/00_Dung_chung/17_Moi_truong.md). Sơ đồ chỉ liệt kê các đường dẫn thường dùng. Tài liệu do nhóm viết đặt tại `docs/` ở gốc repo. Thư mục `code/vam/docs/` chỉ còn các ảnh mà README backend của Xtreme1 dùng.

- **Nguồn Xtreme1** v0.9.3 đã nằm trong `code/vam/`, không nhập lại. Cách so với bản gốc ở [mục 17](../docs/00_Dung_chung/17_Moi_truong.md).
- **Thành viên** lấy nhánh đã tích hợp từ repo nhóm. Sửa và kiểm thử ngay trong mô-đun tương ứng. Chạy Docker Compose tại `code/vam/`. Chạy các lệnh Python dưới đây tại gốc repo.
- **Phần tham khảo CVAT** được đánh giá theo [mục 06](../docs/02_Backend/06_Tich_hop_Xtreme1.md). Khi dùng lại mã đã duyệt, đặt trong mô-đun sử dụng, ghi nguồn và giữ thông báo giấy phép. Không cần bản sao toàn bộ CVAT trong repo.
- **Cấu hình riêng** của máy đặt tại `code/vam/docker-compose.override.yml`. Docker Compose tự đọc và Git bỏ qua tệp này. Khi cần chia sẻ thay đổi cấu hình, cập nhật hướng dẫn hoặc mẫu sạch, không kèm thông tin đăng nhập.

## Phần nhóm viết thêm nằm ở đâu

Mã VAM đặt trong thư mục `vam` riêng, tách khỏi mã Xtreme1. Phần còn lại giữ bố trí gốc để còn đối chiếu và nhận bản vá từ nguồn. Gốc Java dưới đây là `vam/backend/src/main/java/ai/basic/x1/`.

| Cần sửa | Thư mục |
|---|---|
| Địa chỉ API `/vam/v1` | `adapter/api/controller/vam/`, mỗi mảng một controller |
| Dữ liệu gửi lên | `adapter/dto/vam/VamRequests.java` |
| Quy tắc nghiệp vụ, quyền, khóa, lưu nhãn | `usecase/vam/` |
| Bảng dữ liệu | `vam/backend/src/main/resources/db/migration/`, từ V3 trở đi |
| Chặn API gốc trên dữ liệu VAM | `usecase/vam/VamDatasetGuard.java`, được các use case gốc gọi |
| Mở ảnh theo nhiệm vụ, vẽ mặt nạ | `vam/frontend/image-tool/src/businessNew/vam/` và `pages/vam.ts` |
| Mở LiDAR theo nhiệm vụ | `vam/frontend/pc-tool/src/vam/` và `pages/vam.ts` |
| Việc của tôi, duyệt bài | `vam/frontend/main/src/views/vam/` |

Xem [cách chạy bài kiểm tra API](tests/api/README.md) và [bài kiểm tra giao diện](tests/giao_dien/README.md).

## Kiểm tra tài liệu trước khi bàn giao

Từ thư mục gốc của dự án, chạy bằng Python 3.9 trở lên. Không cần cài thư viện ngoài.

```powershell
python -B -m unittest discover -s code/tests -p "test_*.py" -v
```

Bộ kiểm tra đọc 26 mục, liên kết nội bộ, đối chiếu yêu cầu hai chiều với các ca thử và phiếu CSV, kiểm tra phiên bản API cùng dữ liệu mẫu của xe 17. Khi đổi tiêu chí ở mục 22, cập nhật dòng tương ứng trong phiếu mẫu. Lưu kết quả chạy thật ở bản sao riêng. [Kiểm tra mã nguồn](tests/test_vam.py) đối chiếu tên ứng dụng, manifest, biểu tượng và mã định dạng nhập xuất. Các phép kiểm này không chạy dịch vụ.
