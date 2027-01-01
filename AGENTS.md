# AGENTS.md

Hướng dẫn chung cho thành viên và công cụ AI khi sửa repo này. Chi tiết nằm ở các trang được dẫn. Hai nơi nói khác nhau thì báo Lead để sửa, đừng tự chọn.

VAM là công cụ web gán nhãn ảnh, LiDAR và HD Map, phát triển từ Xtreme1 v0.9.3. Frontend dùng Vue 3, backend dùng Spring Boot, dữ liệu nằm ở MySQL và MinIO.

## Bắt đầu

1. Dựng VAM trên máy mình theo [mục 17](docs/00_Dung_chung/17_Moi_truong.md).
2. Xem mình giữ khu nào và được sửa tệp nào ở [mục 18](docs/00_Dung_chung/18_Quy_uoc.md#khu).
3. Đọc cột **Đọc trước** của khu mình. Yêu cầu và tiêu chí đạt ở [mục 03](docs/01_PM_BA/03_Chuc_nang.md) và [mục 22](docs/09_QA/22_Test_cases.md).

## Mã nằm ở đâu

| Phần | Thư mục |
|---|---|
| Trang quản lý, việc của tôi, duyệt | `code/vam/frontend/main/src/views/vam/` |
| Trình vẽ 2D và 2D Segmentation | `code/vam/frontend/image-tool/src/businessNew/vam/` |
| Trình vẽ 3D, 3D Segmentation, HD Map | `code/vam/frontend/pc-tool/src/vam/`, trong đó có `points/` và `map/` |
| Hàm và cột công cụ dùng chung của các trình vẽ | `code/vam/frontend/shared/` |
| API | `code/vam/backend/src/main/java/ai/basic/x1/adapter/api/controller/vam/` |
| Quy tắc nghiệp vụ, lưu nhãn | `code/vam/backend/src/main/java/ai/basic/x1/usecase/vam/` |
| Nâng cấp cơ sở dữ liệu | `code/vam/backend/src/main/resources/db/migration/` |
| Bài kiểm tra, công cụ đổi dữ liệu | `code/tests/`, `code/tools/` |
| Tài liệu | `docs/`, mục lục ở [docs/README.md](docs/README.md) |

## Quy trình

1. Tạo nhánh từ `origin/main` mới nhất, đặt tên theo mã việc, ví dụ `FR-22-giu-nhap`. Mỗi nhánh một chức năng.
2. Viết chức năng ở tệp mới. Trong tệp dùng chung chỉ thêm chỗ gọi.
3. Commit ghi mã ở đầu, ví dụ `[FR-22] Giữ nháp khi mất mạng`. Không thêm dòng `Co-Authored-By`.
4. Mở PR nháp vào `main` sau commit đầu, ghi đủ [các mục của PR](docs/00_Dung_chung/18_Quy_uoc.md#noi-dung-pr).
5. Trước khi xin gộp, lấy `main` mới nhất về nhánh, build và thử lại.
6. Một người khác thử lại, Lead kiểm tra cuối cùng rồi gộp.

Không đẩy thẳng vào `main`, không tự gộp PR, không force-push nhánh người khác đang dùng. Máy chung chỉ chạy bản đã gộp.

## Tránh sửa trùng

- **Ngoài khu của mình** thì nhắn người giữ tệp trước khi sửa.
- **Chỉ Lead sửa** `VamLabelUseCase.java`, `VamRequests.java`, `VamTask.java`, migration, `pom.xml`, `package.json` và tệp Docker Compose.
- **Cần đổi cơ sở dữ liệu** thì dán câu lệnh SQL vào mô tả PR. Lead đặt số, số kế tiếp là V16. Không sửa tệp migration đã có.
- **Không** đổi định dạng hàng loạt, đổi tên hay dời tệp ngoài việc của PR.
- **Gặp xung đột** ở tệp của khu khác thì hỏi người giữ tệp, không tự bỏ phần của họ.

## Chạy và thử

Sửa phần nào build phần đó. Thay `frontend` bằng `backend` khi sửa Java, các bài thử Java chạy luôn trong lúc build. Chạy trong `code/vam`:

```powershell
docker compose -p vamdev build frontend
docker compose -p vamdev up -d frontend
docker compose -p vamdev restart nginx
```

Riêng máy chung của nhóm chạy dưới tên `vam`: bỏ `-p vamdev` trong các lệnh trên, và hỏi Lead trước vì bản này giữ dữ liệu thật.

Kiểm tra tài liệu và tên gọi, chạy từ gốc repo:

```powershell
python -B -m unittest discover -s code/tests -p "test_*.py"
```

- Sửa API hoặc cách lưu thì chạy thêm [bài kiểm tra API](code/tests/api/README.md). Các bài này tạo và sửa dữ liệu, chỉ chạy trên bản thử của mình, không chạy trên máy chung.
- Sửa phần tính toán của giao diện thì chạy [bài kiểm tra giao diện](code/tests/giao_dien/README.md).
- Sửa giao diện thì mở trình duyệt, lưu, tải lại trang và xem nhãn còn đúng không.
- Chỉ ghi “đạt” cho bài đã chạy thật. Chưa chạy thì ghi chưa chạy.

## Quy ước mã

- Giao diện và thông báo lỗi viết tiếng Anh. Tài liệu viết tiếng Việt, câu ngắn.
- Mã VAM đặt trong thư mục `vam`. Chỉ sửa mã gốc Xtreme1 khi không còn cách khác.
- Mọi lần lưu nhãn đi qua API VAM để giữ khóa sửa, phiên bản và chống gửi lặp. Không dùng đường lưu gốc của Xtreme1.
- Đổi API, cấu trúc gói hoặc cách dùng thì sửa tài liệu tương ứng trong cùng PR.
- Thêm thư viện hoặc chép mã từ nơi khác thì báo Lead và kiểm tra giấy phép theo [mục 20](docs/08_DevOps/20_Bao_mat.md).

## Không đưa lên GitHub

Repo này công khai. Không commit, không dán vào PR:

- Mật khẩu, khóa API, tệp `.env`, email, tài khoản thử, địa chỉ máy chung.
- Ảnh, đám mây điểm, nhãn hay ảnh chụp màn hình có dữ liệu Waymo hoặc dataset khác. Ảnh minh họa dùng dữ liệu tự tạo.
- Trọng số mô hình và tệp nặng.

Báo cáo và minh chứng nộp ở repo báo cáo của nhóm, `VAM-Reports-TEAM3`.

## Riêng cho công cụ AI

- Đọc mã hiện có trước khi viết. Thấy tài liệu khác mã thì nêu ra, không tự đoán.
- Làm đúng việc được giao, không sửa thêm phần ngoài yêu cầu.
- Không đọc hay in nội dung `.env`. Không chạy `docker compose down -v`, `git reset --hard` hay lệnh xóa dữ liệu khi người dùng chưa đồng ý.
- Không commit, push hay mở PR khi người dùng chưa yêu cầu.
- Báo đúng bài đã chạy, kết quả và phần còn thiếu.
