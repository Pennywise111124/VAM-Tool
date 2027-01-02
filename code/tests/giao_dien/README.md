# Kiểm tra logic của giao diện

`kiem_tra_logic.ts` kiểm tra phần tính toán của giao diện VAM mà không cần trình duyệt: đổi hình giữa trình vẽ và máy chủ, gộp, tách, cắt, mặt nạ và bản kê khung. Bài này không thay phần thử nút bấm trên trình duyệt. Chưa có bài tự động cho Tab, Enter, Space và màu. Sửa các phần này thì thử tay theo [mục 12](../../../docs/04_Frontend_2D/12_UI_UX.md).

`kiem_tra_nhan.ts` kiểm tra phần khai báo lớp, thuộc tính và đọc JSON nhãn của CVAT ở trang tạo việc. Bài này cũng kiểm cách ghi thời gian ở tab Working time và cách tóm tắt báo cáo khi nhập gói. Chạy bằng lệnh dưới, thay `kiem_tra_logic.ts` bằng `kiem_tra_nhan.ts`.

`kiem_tra_danh_sach.ts` kiểm tra thứ tự việc, hạn làm, tiến độ, tìm kiếm và số trang của danh sách việc. Bài này cần thêm `vue@3.2` ở bước cài gói.

`kiem_tra_tu_luu.ts` kiểm tra hàm tự lưu dùng chung ở `frontend/shared/autosave.ts` với đồng hồ giả: đúng hạn mới lưu, đang vẽ hoặc đang gõ thì chờ, lưu hỏng không gửi liên tục. Bài này cũng cần `vue@3.2`.

`kiem_tra_luoi.ts` kiểm tra phần tính của trang lưới ảnh nhỏ theo lớp: mã việc trên đường dẫn, mốc được chọn và vùng cắt.

`kiem_tra_gop.ts` kiểm tra nút gộp và nút tách vật của trang 2D và 3D khi có hộp tự tính vừa bị kéo mà chưa lưu. Bài này cần thêm `vue@3.2`, `lodash@4`, `three@0.137` và `splaytree@3`.

`kiem_tra_moc.ts` kiểm tra phím K, kéo hộp, hoàn tác và làm lại trước khi lưu, với `VamSession` và `VamTools` thật của trang 2D và 3D, lịch sử lệnh là bản giả. Bài này cần thêm các gói như bài gộp.

`kiem_tra_nhap.ts` kiểm tra chữ góp ý chưa gửi được giữ riêng cho từng người trên cùng một tab. Bài này cần thêm `vue@3.2`.

`kiem_tra_thoi_gian.ts` kiểm tra đồng hồ thời gian thao tác ở `frontend/shared/worktime.ts`: bỏ lúc dừng tay và rời tab, chia cho nhiều nhãn, lưu hỏng rồi gửi lại, nét tô mặt nạ. Bài này cần thêm các gói như bài gộp.

Chạy từ thư mục `code`, cần Docker:

```powershell
docker run --rm -v "${PWD}:/code:ro" node:16 sh -c "mkdir /t && cd /t && npm init -y >/dev/null && npm i --silent esbuild@0.17 uuid@8 && NODE_PATH=/t/node_modules npx esbuild /code/tests/giao_dien/kiem_tra_logic.ts --bundle --platform=node --tsconfig=/code/tests/giao_dien/tsconfig.json --outfile=/t/t.js --log-level=error && node t.js"
```
