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
| `bao-cao/03-nhan-xet-ca1-cho-TV1.md` | 07/12 – Kiểm tra chéo ca 1 |
| `trinh-bay/` | 08/12 – 2 slide, kịch bản 3 phút, 15 câu vấn đáp, bảng kết luận |
| `bang-chung/` | Kết quả mỗi lần chạy script (`results.json` + log) |

## Chạy trên máy có Docker
Chạy từ thư mục `chu-de-06`, sau khi `docker compose up -d --build`:

```
python tv3/scripts/kiem_tra_trien_khai.py
python tv3/scripts/doi_chieu.py --tu-tao
python tv3/scripts/ca4_khoi_phuc.py          # thêm --cho-chup-anh 25 để dừng 25 s lúc Ready = 3 mà chụp Management UI
python tv3/scripts/ca6_xu_ly_lap.py --mo-phong-sap --timeout-rest
python tv3/scripts/tong_hop.py
```
Các script chỉ cần Python 3.10 trở lên, không cần cài thêm thư viện. Trên Windows có thể phải gõ `py` thay cho `python`.

Sau khi chạy, mở `bao-cao/bang-doi-chieu-id.md` để lấy số liệu mới. Rồi sửa các **số in nghiêng** trong `bao-cao/02-…`, `03-…` và `trinh-bay/` cho khớp. Số hiện có là của lượt chạy bằng Docker Compose ngày 04/12 (Docker Desktop trên Windows).

Trên Windows, nếu terminal được mở trước khi cài Docker Desktop thì `docker` chưa có trong PATH. Mở terminal mới, hoặc chạy trước: `$env:PATH="C:\Program Files\Docker\Docker\resources\bin;$env:PATH"`.

## Ghép với TV1 và TV2
Các script chỉ giao tiếp qua **hợp đồng chung** của nhóm: endpoint `/sync/tuition`, `/async/tuition`, `/charges/{request_id}`; queue `tuition.create`; tài khoản `tuition_demo`; tên service `academic`, `finance-api`, `finance-worker`, `rabbitmq`. Mọi ID của TV3 bắt đầu bằng `TV3-`, nên không lẫn với dữ liệu của TV1 (`demo/run.py` dùng `RUN-`) và TV2.

- **Nhóm dùng bộ mã này:** chạy được ngay.
- **Nhóm tìm lại được mã gốc (bản ChatGPT):** chép thư mục `tv3/` sang mã gốc. Sửa `tv3/scripts/config.json` nếu khác ở: đường dẫn SQLite (`database.path`), tên bảng (`database.table`), tên service, hoặc log (nếu mã gốc không ghi ra `logs/`, đổi `commands.logs` thành `commands.logs_neu_ma_nguon_khac`). Phần E và F cần biến `ACK_DELAY_SECONDS` / `FINANCE_DELAY_SECONDS`; mã gốc không có thì bỏ hai cờ đó, phần A–D vẫn chạy.
- **Nhận ID của TV1:** lưu vào `tv3/ids-ca3.json` theo mẫu `ids-ca3-mau.json` (ca 4), hoặc `tv3/ids-ca1-ca2.json` theo mẫu `ids-mau.json` (đối chiếu), rồi chạy với `--ids-file` / `--input`.
- **Thứ tự trong buổi demo chung:** TV1 dừng Finance và gửi (ca 3) → TV2 chụp queue Ready = 3 → TV3 chạy `ca4_khoi_phuc.py --ids-file tv3/ids-ca3.json`. Không chạy script TV3 cùng lúc với `demo/run.py`.

## Chạy không Docker (chỉ Linux)
```
python3 dev/local_stack.py up
export TV3_CONFIG=tv3/scripts/config.local-linux.json
```
Cần `rabbitmq-server` đã bật plugin management và đã có user `tuition_demo`.
