# Bối cảnh cho Claude Code – Chủ đề 06 (người dùng là TV3)

Bài tập lớn học phần Nhập môn Tích hợp Hệ thống. Đề bài, yêu cầu YC01–YC09, phân công và tiêu chí chấm nằm trong `tv3/yeu-cau/`. Mô tả hệ thống xem `README.md`, phần TV3 xem `tv3/README.md`.

## Hiện trạng
- Hệ thống (`app/`, `compose.yaml`, `demo/run.py`) và phần TV3 (`tv3/`) đã viết xong. Đã kiểm thử ngày 03/12/2026 với RabbitMQ thật nhưng **không qua Docker**: `demo/run.py --local` đạt 6/6, các script TV3 đạt toàn bộ tiêu chí.
- Ngày 04/12/2026 đã chạy bằng Docker Compose trên máy người dùng (Docker Desktop, Windows): build không lỗi, `demo/run.py` 6/6, script TV3 đạt toàn bộ. Số liệu trong báo cáo và trình bày đã cập nhật theo lượt này. Docker CLI nằm ở `C:\Program Files\Docker\Docker\resources\bin` (có thể chưa có trong PATH của terminal cũ).
- Ngày 05/12/2026 nhóm đưa **mã nguồn chung** vào `chu-de-06/` (Compose project `tuition-middleware`). Đây là hệ thống chính thức; `app/`, `compose.yaml`, `demo/` ở gốc repo là bản dựng lại cũ, giữ lại để tham khảo và đã ghi rõ (tệp `BAN-CU.md`). Script TV3 đã chỉnh cho mã chung (`config.json` có `compose_dir`, gọi `127.0.0.1` chứ không gọi `localhost`; độ trễ phần E/F qua `tv3/scripts/tv3-tre.override.yaml` + `tre.py`, không sửa mã chung). Lượt chính thức: `02-trien-khai/20261205-223300`, `04-…/20261205-223301`, `05-…/20261205-223403`, `06-…/20261205-225037` (đạt toàn bộ). Báo cáo, slide, tài liệu `tv3/` đã cập nhật theo các lượt này.

## Quy tắc
1. Không bịa số liệu, mã HTTP, log. Số liệu chỉ lấy từ script đã chạy (`tv3/bang-chung/`, `evidence/`).
2. Giữ nguyên hợp đồng chung với TV1/TV2: endpoint, 4 trường payload, queue `tuition.create`, tài khoản `tuition_demo`/`local_demo_only`, tên 4 service. Không đổi những thứ này.
3. ID tự tạo của TV3 luôn bắt đầu bằng `TV3-`. Không chạy script TV3 cùng lúc với `demo/run.py`.
4. Script trong `tv3/scripts/` chỉ dùng thư viện chuẩn Python và phải chạy được trên Windows.
5. Viết tài liệu bằng tiếng Việt. Ghi lại thay đổi vào `tv3/NHAT-KY.md`.
