# Nhật ký TV3

## 2026-12-03
- Viết lại toàn bộ hệ thống theo YC01–YC09 vì không có file mã nguồn gốc của nhóm (link thư viện ChatGPT riêng).
- Kiểm thử với RabbitMQ 3.12 thật, các service chạy dạng tiến trình (Docker Hub bị chặn ở môi trường kiểm tra).
- Kết quả: kiểm tra triển khai 6/6, đối chiếu ca 1–2 4/4, ca 3+4 9/9, ca 6 15/15; demo/run.py --local 6/6.
- Phát hiện: REST timeout (504) nhưng Finance vẫn ghi khoản thu → đã thêm phần F vào ca 6.
- Phát hiện: Management API cập nhật số liệu chậm ~5 giây → các script chờ thay vì đọc một lần.
- Việc còn lại: chạy lại trên Docker, cập nhật số in nghiêng; nhận ID ca 3 từ TV1.

### Thử Docker trên máy cá nhân (tối 03/12)
- Máy chưa có Docker Desktop. Docker Engine 29.1.3 có sẵn trong WSL Ubuntu nhưng **thiếu plugin Compose v2** (`docker compose` báo unknown command), cài cần sudo → chưa cài.
- Build image bằng `docker build` trong WSL: **thành công** khi thêm `--network host`. Không có cờ này thì `pip install` lỗi DNS (`Temporary failure in name resolution`) – lỗi mạng của Docker trong WSL, không phải lỗi mã nguồn.
- Dựng 4 service bằng `docker run`, cấu hình chép theo `compose.yaml` (tạm, đã xóa sau khi thử). Gọi từ Windows qua localhost với ID `TV3-SMOKE-*`:
  sync tạo mới 201, lặp lại 200, khác nội dung 409, payload thiếu trường 422; async 202 rồi `GET /charges/{id}` 200 (worker đã ghi, log có `created` rồi `acked`); ID chưa tạo 404; queue `tuition.create` durable, 1 consumer, 0 message.
- WSL tự tắt khi không còn phiên nào mở → container dừng theo. Bật lại: khoản thu tạo trước đó vẫn còn (volume giữ dữ liệu).
- Lưu ý: `finance-worker` thoát ngay (không tự thử lại) nếu chưa kết nối được RabbitMQ. Trong compose đã có `depends_on: service_healthy` nên bình thường không gặp; nếu RabbitMQ khởi động lại thì phải `docker compose start finance-worker`.
- Chưa chạy các script TV3 chính thức trên Docker (cần `docker compose`) → **chưa sửa số in nghiêng**.

## 2026-12-04
- Đã cài Docker Desktop (Engine 29.10.1, Compose v5.8.1). `docker compose up -d --build`: build và chạy 4 service **không phải sửa gì**.
- `python demo/run.py`: 6/6 ca đạt (`evidence/20261204-085915`).
- Script TV3: kiểm tra triển khai 6/6, đối chiếu ca 1–2 4/4, ca 3+4 9/9.
- Ca 6 lần đầu 12/15: phần F FAIL vì gửi yêu cầu ngay sau khi tạo lại container `finance-api`, lúc uvicorn chưa nghe cổng (nhận 503 sau 30 ms). Bằng chứng lượt lỗi vẫn giữ ở `06-ca6-xu-ly-lap/20261204-090137`.
  Sửa: thêm `wait_finance_ready()` vào `tv3lib.py` và gọi sau 2 lần `recreate_finance_api` trong `ca6_xu_ly_lap.py`. Chạy lại: **15/15** (`20261204-090233`).
- Phát hiện: trong Docker, REST khi Finance dừng trả 503 sau **8 027 ms** (chạy không Docker là 15 ms). Đã đo lại: tra tên `finance-api` từ container `academic` khi `finance-api` dừng mất 8 008 ms rồi báo `Temporary failure in name resolution`, nằm ngoài timeout 3 s của httpx. Không sửa `app/` vì không bắt buộc; đã ghi vào báo cáo như một nhược điểm của đồng bộ.
- Chạy `tong_hop.py`, cập nhật số in nghiêng trong `bao-cao/02`, `03`, `trinh-bay/ket-luan.md`, `slides.md`, `van-dap.md`, `kich-ban-demo-3-phut.md` theo lượt Docker. Cập nhật phần hiện trạng trong `README.md`, `tv3/README.md`, `CLAUDE.md`.
- Việc còn lại: nhận ID ca 3 từ TV1 (`tv3/ids-ca3.json`); xem bằng chứng ca 1 của TV1 để điền kết luận trong `bao-cao/03`.

### Ảnh queue và slide (sáng 04/12)
- Thêm tùy chọn `--cho-chup-anh GIAY` vào `ca4_khoi_phuc.py`: khi queue đạt Ready = 3, script dừng N giây trước khi bật lại Finance (thời gian chờ ghi vào `results.json`).
- Chụp Management UI bằng trình duyệt chạy ngầm. Script chụp chỉ chụp khi chính giao diện hiển thị đúng Ready/Unacked/Consumers.
  - Lượt `20261204-091100`: không chụp được (script chụp đọc sai số). Lượt `20261204-091355`: ảnh bị cắt hẹp, thiếu dòng Consumers. Cả hai lượt vẫn đạt 9/9, bằng chứng giữ nguyên.
  - Lượt dùng chính thức: `20261204-091514` (9/9). Ảnh `queue-truoc-khoi-phuc.png` (09:14:42: Ready 3, Unacked 0, Consumers 0) và `queue-sau-khoi-phuc.png` (09:15:17: Ready 0, Unacked 0, Consumers 1), lưu trong thư mục lượt đó và trong `trinh-bay/anh/`.
- REST khi Finance dừng ở lượt này: 503 sau 8 028 ms (lượt 090050: 8 027 ms), nên hiện tượng 8 giây lặp lại ổn định.
- Chuyển số liệu ca 3/4 trong `bao-cao/02`, `trinh-bay/ket-luan.md`, `slides.md`, `van-dap.md` sang lượt 091514. Thời gian từ gửi đến commit 37 054 – 37 088 ms (gồm 25 s chờ chụp ảnh); vẫn giữ số của lượt 090050 (11 161 – 11 196 ms) để so sánh. Chèn 2 ảnh vào `bao-cao/02`.
- Sửa ô "Người gọi thấy lỗi ngay" trong `ket-luan.md` cho khớp phát hiện 8 giây.
- Dựng deck 5 slide (bìa, phục hồi kèm 2 ảnh, sơ đồ ack sau commit, bảng 6 tình huống lặp, kết luận), có ghi chú người nói lấy từ kịch bản demo: https://claude.ai/artifact/5uYHHGvVszamYi2gZNBzvt (đang để riêng tư).
- Xuất báo cáo PDF theo mẫu báo cáo cá nhân (khối tiêu đề, bảng thông tin, Hình – Mô tả – Đoạn mã): `bao-cao/TV3_BaoCao_PhucHoi_XuLyLap.pdf`, 10 trang. Chụp thêm 3 ảnh thật từ Swagger Finance (trang /docs, tra ID ca 1 trả 200, tra ID chưa tạo trả 404). Ô Lớp/Nhóm và link Git để trống, chờ điền.
- Xuất slide ra `trinh-bay/TV3_Slides_PhucHoi_XuLyLap.pdf` (5 trang 16:9, dựng từ đúng các file của deck).
- Bìa báo cáo: thêm dòng "Giảng viên hướng dẫn: Nguyễn Huy Trung"; Lớp/Nhóm: "Nhập môn Tích hợp Hệ thống – Nhóm 6 – Lớp 01"; link Git để trống theo yêu cầu. Đã xuất lại PDF (10 trang).
- Tạo repo git riêng trong `chu-de-06` (nhánh `main`), bỏ `evidence/` khỏi `.gitignore` để đưa bằng chứng `demo/run.py` lên. Commit đầu tiên gồm 86 file; `logs/` và `__pycache__/` không đưa lên. Đã đẩy lên https://github.com/Dungnony/THHT-detai06 (nhánh `main`).
- Điền link repository vào bìa báo cáo, xuất lại PDF (10 trang).
