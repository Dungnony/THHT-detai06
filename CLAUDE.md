# Bối cảnh cho Claude Code – Chủ đề 06 (người dùng là TV3)

Bài tập lớn học phần Nhập môn Tích hợp Hệ thống. Đề bài, yêu cầu YC01–YC09, phân công và tiêu chí chấm nằm trong `tv3/yeu-cau/`. Mô tả hệ thống xem `README.md`, phần TV3 xem `tv3/README.md`.

## Hiện trạng
- Hệ thống chính thức là **mã nguồn chung của nhóm** trong `chu-de-06/` (Compose project `tuition-middleware`). TV3 không sửa dòng nào của mã chung.
- Bản hệ thống TV3 tự dựng lại lúc đầu (`app/`, `compose.yaml`, `demo/`, `dev/`, `evidence/` ở gốc repo) và bằng chứng TV3 ngày 03–04/12 chạy trên bản đó **đã gỡ khỏi repo ngày 06/12/2026** (vẫn còn trong lịch sử git, trước commit gỡ).
- Script TV3 (`tv3/scripts/`) chạy trên mã chung: `config.json` có `"compose_dir": "chu-de-06"`, gọi `127.0.0.1` chứ không gọi `localhost`; độ trễ phần E/F qua `tv3/scripts/tv3-tre.override.yaml` + `tre.py`. Docker CLI nằm ở `C:\Program Files\Docker\Docker\resources\bin` (có thể chưa có trong PATH của terminal cũ).
- Lượt chính thức (05/12/2026, Docker Desktop): nhóm `chu-de-06/evidence/493ce8a337` (6/6); TV3 `02-trien-khai/20261205-223300`, `04-…/20261205-223301`, `05-…/20261205-223403`, `06-…/20261205-225037`, `07-kiem-tra-cheo-ca1/20261205-225536` (đạt toàn bộ).
- Báo cáo chung: hướng dẫn sửa phần TV3 ở `tv3/bao-cao/sua-bao-cao-chung-phan-TV3.md`, bản xem trước `tv3/bao-cao/Bao_cao_chung_chi_phan_TV3.pdf`.

## Quy tắc
1. Không bịa số liệu, mã HTTP, log. Số liệu chỉ lấy từ script đã chạy (`tv3/bang-chung/`, `evidence/`).
2. Giữ nguyên hợp đồng chung với TV1/TV2: endpoint, 4 trường payload, queue `tuition.create`, tài khoản `tuition_demo`/`local_demo_only`, tên 4 service. Không đổi những thứ này.
3. ID tự tạo của TV3 luôn bắt đầu bằng `TV3-`. Không chạy script TV3 cùng lúc với `demo/run.py`.
4. Script trong `tv3/scripts/` chỉ dùng thư viện chuẩn Python và phải chạy được trên Windows.
5. Viết tài liệu bằng tiếng Việt. Ghi lại thay đổi vào `tv3/NHAT-KY.md`.
