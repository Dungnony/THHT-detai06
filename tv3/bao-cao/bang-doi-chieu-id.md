# Bảng đối chiếu ID và kết quả kiểm thử (TV3)

Tệp này do `tv3/scripts/tong_hop.py` sinh ra từ bằng chứng mới nhất trong `tv3/bang-chung/`. Chạy lại script sau mỗi lần kiểm thử để cập nhật.

## Kết quả theo ca

| Ca | Lượt bằng chứng | Kết luận | Tiêu chí đạt |
|---|---|---|---|
| Kiểm tra triển khai | `02-trien-khai/20261204-090012` | ĐẠT | 6/6 |
| Đối chiếu ca 1, 2 | `04-doi-chieu-ca1-ca2/20261204-090013` | ĐẠT | 4/4 |
| Ca 3 + 4: gián đoạn và khôi phục | `05-ca4-khoi-phuc/20261204-091514` | ĐẠT | 9/9 |
| Ca 6: xử lý lặp | `06-ca6-xu-ly-lap/20261204-090233` | ĐẠT | 15/15 |

## Bảng đối chiếu ID

Thời gian theo giờ Việt Nam (UTC+7). *Đến phản hồi* = response_at − sent_at; *đến commit* = processed_at − sent_at.

| request_id | Ca | Kênh | HTTP gửi | Có trong Finance | Khớp payload | Số dòng | sent_at | processed_at | Đến phản hồi (ms) | Đến commit (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| TV3-CA1-1204090013-646 | 1 | REST | 201 | Có | Có | 1 | 2026-12-04T09:00:13.115+07:00 | 2026-12-04T09:00:13.125+07:00 | 15 | 10 |
| TV3-CA2-1204090013-870 | 2 | RabbitMQ | 202 | Có | Có | 1 | 2026-12-04T09:00:13.137+07:00 | 2026-12-04T09:00:13.150+07:00 | 13 | 13 |
| TV3-CA3R-1204091423-980 | 3 | REST | 503 | Không | — | 0 | 2026-12-04T09:14:23.911+07:00 | — | 8028 | — |
| TV3-CA3A1-1204091431-551 | 3 → 4 | RabbitMQ | 202 | Có | Có | 1 | 2026-12-04T09:14:31.933+07:00 | 2026-12-04T09:15:09.021+07:00 | — | 37088 |
| TV3-CA3A2-1204091431-593 | 3 → 4 | RabbitMQ | 202 | Có | Có | 1 | 2026-12-04T09:14:31.967+07:00 | 2026-12-04T09:15:09.032+07:00 | — | 37065 |
| TV3-CA3A3-1204091431-565 | 3 → 4 | RabbitMQ | 202 | Có | Có | 1 | 2026-12-04T09:14:31.985+07:00 | 2026-12-04T09:15:09.039+07:00 | — | 37054 |
| TV3-CA6-1204090157-874 | 6 (A–D) | RabbitMQ ×2, REST ×2, RabbitMQ khác nội dung | 202/202, 409, 200, 202 | Có | Có | 1 | 2026-12-04T09:01:57.979+07:00 | 2026-12-04T09:01:57.991+07:00 | — | 12 |
| TV3-CA6E-1204090159-512 | 6E (worker chết trước ack) | RabbitMQ | 202 | Có | Có | 1 | — | 2026-12-04T09:01:59.791+07:00 | — | — |
| TV3-CA6F-1204090226-630 | 6F (timeout rồi gửi lại) | REST ×2 | 504, 200 | Có | Có | 1 | 2026-12-04T09:02:26.129+07:00 | 2026-12-04T09:02:31.147+07:00 | 3016 | 5018 |
