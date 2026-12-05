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

## 2026-12-05 – Chuyển sang mã nguồn chung của nhóm
- Nhóm đưa mã nguồn chung vào `chu-de-06/` (Compose project `tuition-middleware`, RabbitMQ 4.4.1, cổng chỉ mở trên 127.0.0.1). Build và chạy **không sửa dòng nào**. Lúc build có lỗi mạng tạm thời (kéo image RabbitMQ bị "short read", pip "Network is unreachable"); chạy lại thì qua.
- `chu-de-06/demo/run.py`: 6/6 (`chu-de-06/evidence/493ce8a337`).
- Khác biệt của mã chung so với bản dựng lại, đã chỉnh script TV3 cho khớp (không đổi hợp đồng chung):
  - Log JSON ra stdout → đọc bằng `docker compose logs`; `config.json` thêm `"compose_dir": "chu-de-06"`.
  - Bảng `charges` không có `processed_at`, `send_id`; cột kênh là `source` (`rest`/`amqp`). `processed_at` lấy từ sự kiện `created` trong log (`tv3lib.commit_at`). Thời gian log theo UTC.
  - Ghi bằng `INSERT ... ON CONFLICT DO NOTHING` (không có `BEGIN IMMEDIATE`). Xung đột qua queue: worker log `conflict` rồi `rejected` (`basic_reject(requeue=False)`), không có sự kiện `acked`.
  - Không có biến tạo độ trễ → thêm `scripts/tv3-tre.override.yaml` + `scripts/tre.py` để chèn độ trễ cho phần E, F của ca 6 bằng cách thay lệnh khởi động container; xong thì tạo lại bằng `compose.yaml` gốc. Script đọc log **trước** khi tạo lại container (tạo lại thì log cũ mất).
- Phát hiện: gọi `localhost` từ Windows chậm thêm khoảng 2 s (thử IPv6 trước, đo 2 041 ms so với 20 ms với 127.0.0.1). Đổi `config.json` sang `127.0.0.1`. Lượt `02-trien-khai/20261205-222818`, `04-doi-chieu-ca1-ca2/20261205-222827`, `05-ca4-khoi-phuc/20261205-223130` chạy với localhost nên **không dùng** (số Academic đo không bị ảnh hưởng, chỉ số đo phía client).
- Lượt chính thức (127.0.0.1): kiểm tra triển khai 6/6 (`20261205-223300`), đối chiếu ca 1–2 4/4 (`20261205-223301`), ca 3+4 9/9 (`20261205-223403`, có ảnh queue 22:33:28 và 22:34:03), ca 6 **16/16** (`20261205-223251`).
- REST khi Finance dừng: 503 sau **4 006 ms** (Academic đo). Đo trong container `academic`: tra tên `finance-api` mất 4 006 ms rồi báo `No address associated with hostname`; httpx `ConnectError` sau 4 038 ms. Con số 8 s ngày 04/12 là của bản dựng lại.
- Cập nhật theo lượt mới: `bao-cao/01` (viết lại theo mã chung), `02`, `03`, `bang-doi-chieu-id.md`, `trinh-bay/ket-luan.md`, `slides.md`, `van-dap.md` (câu 3, 4, 7, 9, 11–14), `kich-ban-demo-3-phut.md`, `tv3/README.md`; báo cáo PDF (10 trang) và slide PDF (5 trang) xuất lại với số và ảnh mới.
- `tong_hop.py`: đổi giờ UTC sang giờ Việt Nam, dùng số Academic đo cho ca 3 và 6F. Ô `processed_at` của ca 6A để trống vì log worker của lượt `223251` đã mất khi phần E tạo lại worker; `ca6_xu_ly_lap.py` nay đọc `processed_at` của phần A ngay sau phần A (áp dụng từ lượt chạy sau).
- Bản dựng lại cũ ở gốc repo (`app/`, `compose.yaml`, `demo/`, `Dockerfile`, `evidence/`, bằng chứng TV3 ngày 03–04/12) vẫn còn, chờ nhóm quyết định xóa hay giữ làm tham khảo.
- Deck trên claude.ai (link ở mục 04/12) **chưa cập nhật**, vẫn là số cũ; dùng tệp `trinh-bay/TV3_Slides_PhucHoi_XuLyLap.pdf`.
- Theo quyết định của người dùng: **giữ** bản dựng lại cũ, ghi rõ là bản cũ (khung lưu ý đầu `README.md` gốc, tệp `BAN-CU.md` trong `app/`, `demo/`, `dev/`, `evidence/`, dòng chú thích đầu `compose.yaml` và `Dockerfile` gốc). Commit và đẩy lên GitHub cùng thư mục mã chung `chu-de-06/`.

### Sửa nốt (tối 05/12)
- `ca6_xu_ly_lap.py`: chép log của `finance-worker` và `finance-api` trước mỗi lần tạo lại container, nên `worker-events.log` giữ đủ log của cả lượt (trước đây chỉ còn log của container cuối). Phần A lưu `processed_at` ngay sau khi chạy.
- Chạy lại ca 6: **16/16** (`06-ca6-xu-ly-lap/20261205-225037`, `worker-events.log` 12 dòng). Lượt này thay lượt `223251` làm lượt chính thức. Số mới: 6A commit sau 19 ms; 6E commit 22:49:56.966, kill 22:50:06.605, Ready = 1 lúc 22:50:16.690, giao lại (redelivered = true) lúc 22:50:17.490 → `duplicate`; 6F 504 sau 3 008 ms, Finance commit ở +5 021 ms, gửi lại 200 `duplicate`.
- Cập nhật số ca 6 trong `bao-cao/02`, `bang-doi-chieu-id.md` (không còn ô trống), `trinh-bay/ket-luan.md`, `kich-ban-demo-3-phut.md`, `CLAUDE.md`; xuất lại báo cáo PDF (10 trang) và slide PDF (5 trang).
- Cập nhật deck trên claude.ai (phiên bản 7): số liệu mã chung 05/12 và 2 ảnh queue mới.

### Kiểm tra chéo ca 1 (tối 05/12)
- Chưa có bằng chứng riêng của TV1, nên dùng bằng chứng chung `chu-de-06/evidence/493ce8a337` (do `demo/run.py` sinh). Thêm script `scripts/kiem_tra_cheo_ca1.py`: đi hết checklist trên `results.json` + `events.log`, tra lại ID trên Finance, tự thử thêm ca số tiền âm (ID `TV3-CA1NEG-…`). Kết quả **8/8** (`07-kiem-tra-cheo-ca1/20261205-225536`): ca 1 201 sau 32 ms, commit sau 30 ms, khớp đủ 3 trường; số tiền âm 422, tra lại 404.
- Viết lại `bao-cao/03-nhan-xet-ca1-cho-TV1.md` (không còn chỗ [ĐIỀN]), có 4 góp ý: thêm ca số tiền âm, `verify_row` so đủ 3 trường, in số thời gian, và ca 3 của lượt nhóm là 503 sau **8 009 ms** (TV3: 4 006 ms).
- Vì hai lượt chênh nhau (4 006 và 8 009 ms), ghi "503 sau 4–8 giây, lâu hơn timeout 3 s" trong `bao-cao/02`, `trinh-bay/ket-luan.md`, `van-dap.md` câu 7 và báo cáo PDF (xuất lại, 10 trang). `tong_hop.py` thêm dòng kiểm tra chéo ca 1.
