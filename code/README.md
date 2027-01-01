# Mã nguồn và công cụ VAM

Ứng dụng nằm trong `code/vam`, phát triển từ [Xtreme1 v0.9.3](https://github.com/xtreme1-io/xtreme1/tree/v0.9.3) theo [giấy phép Apache 2.0](vam/LICENSE.txt). Dựng và build theo [mục 17](../docs/00_Dung_chung/17_Moi_truong.md). Nơi cần sửa cho từng phần xem [AGENTS.md](../AGENTS.md), cách các phần nối với nhau xem [kiến trúc](../docs/02_Backend/05_Kien_truc.md).

## Cấu trúc

```text
code/
├── README.md                 Trang này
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
    ├── .env.example          Mẫu cấu hình khi mở cho máy khác
    ├── docker-compose.model-thu.yml  Bật thêm model-thu
    └── LICENSE.txt           Giấy phép gốc
```

Sơ đồ chỉ liệt kê các đường dẫn thường dùng.

- **Mã VAM** đặt trong các thư mục tên `vam`, tách khỏi mã Xtreme1 để còn đối chiếu với bản gốc. API gốc trên dữ liệu VAM bị chặn ở `VamDatasetGuard.java`.
- **Mã lấy từ CVAT** theo [mục 06](../docs/02_Backend/06_Tich_hop_Xtreme1.md): đặt trong phần dùng nó, ghi nguồn và giữ thông báo giấy phép.
- **Cấu hình riêng của máy** đặt tại `code/vam/docker-compose.override.yml`. Docker Compose tự đọc và Git bỏ qua tệp này. Cần chia sẻ thay đổi thì sửa hướng dẫn hoặc tệp mẫu, không kèm thông tin đăng nhập.
- **`code/vam/docs/`** chỉ còn ảnh mà README backend của Xtreme1 dùng. Tài liệu của nhóm nằm ở `docs/` tại gốc repo.
- **`code/vam/.github/`** là quy trình kiểm tra của bản gốc, không tự chạy. Quy trình build image của nhóm nằm ở `.github/workflows/image.yml` tại gốc repo.

<a id="ten-giu-nguyen"></a>

## Tên phải giữ nguyên

Tên kỹ thuật mới dùng `vam`, tên trên giao diện dùng `VAM`. Các tên sau giữ như Xtreme1 vì dữ liệu cũ còn dùng: gói Java `ai.basic.x1`, tên cơ sở dữ liệu MySQL, bucket, khóa Redis, phiên bản định dạng xuất và giá trị API `XTREME1`. Tên image, SDK, địa chỉ dịch vụ của bên thứ ba, dữ liệu mẫu và tài liệu nguồn cũng giữ nguyên.

<a id="kiem-tra"></a>

## Các bài kiểm tra

| Bài | Khi nào chạy | Cần gì |
|---|---|---|
| Tài liệu và tên gọi | Trước mọi PR | Python 3.9 trở lên |
| [API](tests/api/README.md) | Sửa API hoặc cách lưu | Một bản VAM thử đang chạy |
| [Giao diện](tests/giao_dien/README.md) | Sửa phần tính toán của giao diện | Xem trang hướng dẫn |
| [QC](tests/qc/README.md) | Sửa luật QC | Xem trang hướng dẫn |
| Java | Chạy sẵn khi build backend | Docker |

Chạy bài tài liệu và tên gọi từ gốc repo:

```powershell
python -B -m unittest discover -s code/tests -p "test_*.py" -v
```

`test_docs.py` kiểm tra số mục, liên kết nội bộ, yêu cầu khớp với ca thử và phiếu CSV, các ví dụ JSON. Đổi tiêu chí ở mục 22 thì sửa dòng tương ứng trong phiếu. `test_vam.py` kiểm tra tên và nhận diện VAM trong mã. Hai bài này không chạy dịch vụ.
