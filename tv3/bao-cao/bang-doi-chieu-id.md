# Bảng đối chiếu ID và kết quả kiểm thử (TV3)

Tệp này do `tv3/scripts/tong_hop.py` sinh ra từ bằng chứng mới nhất trong `tv3/bang-chung/`. Chạy lại script sau mỗi lần kiểm thử để cập nhật.

## Kết quả theo ca

| Ca | Lượt bằng chứng | Kết luận | Tiêu chí đạt |
|---|---|---|---|
| Kiểm tra triển khai | `02-trien-khai/20261205-223300` | ĐẠT | 6/6 |
| Đối chiếu ca 1, 2 | `04-doi-chieu-ca1-ca2/20261205-223301` | ĐẠT | 4/4 |
| Ca 3 + 4: gián đoạn và khôi phục | `05-ca4-khoi-phuc/20261205-223403` | ĐẠT | 9/9 |
| Ca 6: xử lý lặp | `06-ca6-xu-ly-lap/20261205-225037` | ĐẠT | 16/16 |
| Kiểm tra chéo ca 1 (bằng chứng nhóm) | `07-kiem-tra-cheo-ca1/20261205-225536` | ĐẠT | 8/8 |

## Bảng đối chiếu ID

Thời gian đổi sang giờ Việt Nam (UTC+7); log gốc của mã chung ghi theo UTC. *Đến phản hồi* = response_at − sent_at (Academic đo); *đến commit* = processed_at − sent_at. `processed_at` lấy từ log Finance (sự kiện `created`), vì bảng `charges` của mã chung không có cột này.

| request_id | Ca | Kênh | HTTP gửi | Có trong Finance | Khớp payload | Số dòng | sent_at | processed_at | Đến phản hồi (ms) | Đến commit (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| TV3-CA1-1205223300-492 | 1 | REST | 201 | Có | Có | 1 | 2026-12-05T22:33:00.348+07:00 | 2026-12-05T22:33:00.358+07:00 | 11 | 10 |
| TV3-CA2-1205223300-807 | 2 | RabbitMQ | 202 | Có | Có | 1 | 2026-12-05T22:33:00.362+07:00 | 2026-12-05T22:33:00.375+07:00 | 9 | 13 |
| TV3-CA3R-1205223316-886 | 3 | REST | 503 | Không | — | 0 | 2026-12-05T22:33:16.102+07:00 | — | 4006 | — |
| TV3-CA3A1-1205223320-827 | 3 → 4 | RabbitMQ | 202 | Có | Có | 1 | 2026-12-05T22:33:20.136+07:00 | 2026-12-05T22:33:54.242+07:00 | — | 34106 |
| TV3-CA3A2-1205223320-472 | 3 → 4 | RabbitMQ | 202 | Có | Có | 1 | 2026-12-05T22:33:20.176+07:00 | 2026-12-05T22:33:54.246+07:00 | — | 34070 |
| TV3-CA3A3-1205223320-118 | 3 → 4 | RabbitMQ | 202 | Có | Có | 1 | 2026-12-05T22:33:20.186+07:00 | 2026-12-05T22:33:54.249+07:00 | — | 34063 |
| TV3-CA6-1205224951-288 | 6 (A–D) | RabbitMQ ×2, REST ×2, RabbitMQ khác nội dung | 202/202, 409, 200, 202 | Có | Có | 1 | 2026-12-05T22:49:51.779+07:00 | 2026-12-05T22:49:51.798+07:00 | — | 19 |
| TV3-CA6E-1205224956-815 | 6E (worker chết trước ack) | RabbitMQ | 202 | Có | Có | 1 | — | 2026-12-05T22:49:56.966+07:00 | — | — |
| TV3-CA6F-1205225028-775 | 6F (timeout rồi gửi lại) | REST ×2 | 504, 200 | Có | Có | 1 | 2026-12-05T22:50:28.581+07:00 | 2026-12-05T22:50:33.602+07:00 | 3008 | 5021 |
