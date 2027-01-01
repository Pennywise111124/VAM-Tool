# Kiểm tra QC tự động

`ThuQc.java` chạy TC-25: cài lỗi có vị trí đã biết vào hộp Waymo gốc rồi đếm số bắt được, bỏ sót và báo nhầm của `VamQualityRules`. Bài này không cần máy chủ và không dựng cả backend. Thư mục `stub/` thay lớp `VamLabelUseCase`, chỉ giữ danh sách mà phép nội suy dùng.

Cần JDK 11 trở lên, ba tệp jar của Jackson 2 (`databind`, `core`, `annotations`) và `doan.json` do [waymo_sang_xtreme1.py](../../tools/waymo_sang_xtreme1.py) tạo. Dữ liệu Waymo để ngoài repo.

Chạy từ thư mục `code`, thay `<jackson>` bằng thư mục chứa ba tệp jar và `<ra>` bằng một thư mục tạm:

```powershell
javac -encoding UTF-8 -cp "<jackson>/*" -d <ra> vam/backend/src/main/java/ai/basic/x1/usecase/vam/VamInterpolation.java vam/backend/src/main/java/ai/basic/x1/usecase/vam/VamQualityRules.java tests/qc/stub/VamLabelUseCase.java tests/qc/ThuQc.java
java -cp "<ra>;<jackson>/*" ai.basic.x1.usecase.vam.ThuQc 1000 <đoạn 1>/doan.json <đoạn 2>/doan.json
```

Đạt khi ở 10 Hz mỗi loại lỗi thô bắt đủ 1.000/1.000 đúng khung và số hộp sạch bị báo không quá 1%. Các mức mốc thưa hơn và các dòng “khó” (lỗi sát giới hạn, vật mỏng, hai vật gần nhau) chỉ để đo. Mỗi lần chạy dùng cùng số ngẫu nhiên nên kết quả lặp lại được. Khi đổi ngưỡng, chọn trên hai đoạn và chấm trên đoạn thứ ba.

Các trường hợp biên nằm trong `VamQualityRulesTest.java` của backend.
