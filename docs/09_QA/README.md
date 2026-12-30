# QA và đánh giá

[Toàn bộ vai trò](../README.md)

Sao chép [phiếu nghiệm thu 50 ca](Mau_nghiem_thu.csv) theo từng bản phát hành. Chốt mẫu đối chứng và dữ liệu thử riêng cho từng ca. Phân công kiểm tra chéo.

**Xtreme1 v0.9.3.** Chạy trên bản build từ mã nhóm, ghi commit của cả VAM và tag nền.

## Tài liệu chính

- [21 · Kế hoạch kiểm thử](21_Test_plan.md) · Đợt 1
- [22 · Bộ ca kiểm thử và biên bản](22_Test_cases.md) · Đợt 2
- [23 · Đo hiệu năng, năng suất và chất lượng](23_Danh_gia.md) · Đợt 3
- [25 · Khảo sát và cải tiến](25_Khao_sat.md) · Đợt 3

## Cần thống nhất với phần khác

- [01 · Phân tích yêu cầu và phạm vi nghiệm thu](../01_PM_BA/01_Yeu_cau.md)
- [02 · Quy tắc nghiệp vụ và phân quyền](../01_PM_BA/02_Nghiep_vu.md)
- [03 · Đặc tả chức năng và truy vết yêu cầu](../01_PM_BA/03_Chuc_nang.md)
- [11 · Truy cập đồng thời và toàn vẹn dữ liệu](../02_Backend/11_Dong_thoi.md)
- [19 · Triển khai và vận hành](../08_DevOps/19_Van_hanh.md)
- [24 · Hướng dẫn sử dụng theo vai trò](../00_Dung_chung/24_Su_dung.md)
- [26 · Báo cáo kỹ thuật và kịch bản demo](../00_Dung_chung/26_Bao_cao_demo.md)

## Bàn giao

Biên bản 50 ca thuộc 49 nhóm mã, lỗi tái hiện được, kết quả 5 loại nhãn và khảo sát người dùng.

PM xác nhận điều kiện ra bản. DevOps đối chiếu kết quả đo cùng cấu hình và nhật ký.

Ghi mã phiên bản, dữ liệu đã dùng, điều kiện thử, kết quả và lỗi còn lại trong minh chứng Phase 2. Chỉ lưu dữ liệu được phép chia sẻ.

## Kiểm tra tài liệu trước khi bàn giao

Từ thư mục gốc của dự án, chạy bằng Python 3.9 trở lên. Không cần cài thư viện ngoài.

```powershell
python -B -m unittest discover -s code/tests -p "test_docs.py" -v
```

Bộ kiểm tra đọc 26 mục, liên kết nội bộ, đối chiếu yêu cầu hai chiều với các ca thử và phiếu CSV, kiểm tra phiên bản API cùng dữ liệu mẫu của xe 17. Khi đổi tiêu chí ở mục 22, cập nhật dòng tương ứng trong phiếu mẫu. Lưu kết quả chạy thật ở bản sao riêng. Các phép kiểm này chỉ đánh giá tài liệu.
