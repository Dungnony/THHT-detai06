# Phần việc của TV3

Phạm vi: YC02, YC05, YC07, YC08. Gồm tra cứu khoản thu, phục hồi sau gián đoạn (ca 4), xử lý lặp (ca 6), bảng đối chiếu ID, báo cáo phần "Phục hồi và nhất quán dữ liệu", và trình bày 3 phút.

## Tệp
| Tệp | Việc trong bảng phân công |
|---|---|
| `bao-cao/01-phan-tich-finance.md` | 02/12 – Cách tra khoản thu, khóa chính, quy tắc trùng ID |
| `scripts/kiem_tra_trien_khai.py` | 03/12 – Volume SQLite dùng chung, API Finance, ID chưa tạo trả 404 |
| `scripts/doi_chieu.py` | 04/12 – Đối chiếu ID của ca 1 và 2 |
| `scripts/ca4_khoi_phuc.py` | 05/12 – Ca 4 (tự diễn tập cả ca 3, hoặc dùng ID TV1 bàn giao) |
| `scripts/ca6_xu_ly_lap.py` | 06/12 – Ca 6 (A–D, thêm E: worker chết trước ack, F: timeout rồi gửi lại) |
| `scripts/tong_hop.py` → `bao-cao/bang-doi-chieu-id.md` | 07/12 – Bảng đối chiếu ID, tự sinh từ bằng chứng |
| `bao-cao/02-phuc-hoi-va-nhat-quan.md` | 07/12 – Phần báo cáo chính |
| `scripts/kiem_tra_cheo_ca1.py` → `bao-cao/03-nhan-xet-ca1-cho-TV1.md` | 07/12 – Kiểm tra chéo ca 1 trên bằng chứng `demo/run.py` của nhóm |
| `trinh-bay/` | 08/12 – 2 slide, kịch bản 3 phút, 15 câu vấn đáp, bảng kết luận |
| `bang-chung/` | Kết quả mỗi lần chạy script (`results.json` + log) |

## Chạy trên máy có Docker
Mã nguồn chung của nhóm nằm ở `chu-de-06/` (trong repo này). Khởi động hệ thống trong thư mục đó: `docker compose up -d --build`. Sau đó chạy các script từ **gốc repo**; `config.json` có `"compose_dir": "chu-de-06"` nên script tự chạy `docker compose` trong thư mục mã chung:

```
python tv3/scripts/kiem_tra_trien_khai.py
python tv3/scripts/doi_chieu.py --tu-tao
python tv3/scripts/ca4_khoi_phuc.py          # thêm --cho-chup-anh 25 để dừng 25 s lúc Ready = 3 mà chụp Management UI
python tv3/scripts/ca6_xu_ly_lap.py --mo-phong-sap --timeout-rest
python tv3/scripts/kiem_tra_cheo_ca1.py   # đọc lượt mới nhất trong chu-de-06/evidence/
python tv3/scripts/tong_hop.py
```
Các script chỉ cần Python 3.10 trở lên, không cần cài thêm thư viện. Trên Windows có thể phải gõ `py` thay cho `python`.

Sau khi chạy, mở `bao-cao/bang-doi-chieu-id.md` để lấy số liệu mới. Rồi sửa các **số in nghiêng** trong `bao-cao/02-…`, `03-…` và `trinh-bay/` cho khớp. Số hiện có là của lượt chạy mã nguồn chung bằng Docker Compose ngày 05/12/2026 (Docker Desktop trên Windows, RabbitMQ 4.4.1).

Lưu ý: `config.json` gọi `127.0.0.1` chứ không gọi `localhost`. Compose chỉ mở cổng trên 127.0.0.1, còn trên Windows `localhost` được thử IPv6 trước nên mỗi yêu cầu chậm thêm khoảng 2 giây, làm sai số đo phía client.

Trên Windows, nếu terminal được mở trước khi cài Docker Desktop thì `docker` chưa có trong PATH. Mở terminal mới, hoặc chạy trước: `$env:PATH="C:\Program Files\Docker\Docker\resources\bin;$env:PATH"`.

## Ghép với TV1 và TV2
Các script chỉ giao tiếp qua **hợp đồng chung** của nhóm: endpoint `/sync/tuition`, `/async/tuition`, `/charges/{request_id}`; queue `tuition.create`; tài khoản `tuition_demo`; tên service `academic`, `finance-api`, `finance-worker`, `rabbitmq`. Mọi ID của TV3 bắt đầu bằng `TV3-`, nên không lẫn với dữ liệu của `chu-de-06/demo/run.py` (ID bắt đầu bằng mã lượt chạy, vd. `493ce8a337-`) và của TV1, TV2.

- **Mã nguồn chung (`chu-de-06/`):** đã chạy được ngày 05/12, **không sửa dòng nào** của mã chung. Log đọc bằng `docker compose logs` (mã chung ghi JSON ra stdout). `processed_at` không có trong bảng `charges` nên script lấy từ sự kiện `created` trong log.
- **Phần E, F của ca 6:** mã chung không có biến tạo độ trễ, nên TV3 dùng `scripts/tv3-tre.override.yaml` + `scripts/tre.py`. Tệp override chỉ thay lệnh khởi động container `finance-worker`/`finance-api` để bọc hàm `database.record` (ngủ sau COMMIT hoặc trước khi ghi). Xong phần đó, script tạo lại container bằng `compose.yaml` gốc.
- **Nhận ID của TV1:** lưu vào `tv3/ids-ca3.json` theo mẫu `ids-ca3-mau.json` (ca 4), hoặc `tv3/ids-ca1-ca2.json` theo mẫu `ids-mau.json` (đối chiếu), rồi chạy với `--ids-file` / `--input`.
- **Thứ tự trong buổi demo chung:** TV1 dừng Finance và gửi (ca 3) → TV2 chụp queue Ready = 3 → TV3 chạy `ca4_khoi_phuc.py --ids-file tv3/ids-ca3.json`. Không chạy script TV3 cùng lúc với `demo/run.py`.

## Chạy không Docker (chỉ Linux, bản dựng lại cũ)
Phần này chỉ áp dụng cho bản dựng lại ở gốc repo (`app/`, `dev/`) dùng trước khi có mã chung, không dùng cho `chu-de-06/`.
```
python3 dev/local_stack.py up
export TV3_CONFIG=tv3/scripts/config.local-linux.json
```
Cần `rabbitmq-server` đã bật plugin management và đã có user `tuition_demo`.
