# Nội dung 2 slide của TV3

## Slide 1 – Finance ngừng: yêu cầu không mất, tự xử lý bù

**Tiêu đề:** Bất đồng bộ giữ được yêu cầu khi Finance ngừng

- Dừng Finance → REST trả **503 sau 4 006 ms** (lâu hơn timeout 3 s, do DNS Docker không còn tên `finance-api`). Người gọi phải tự gửi lại.
- 3 yêu cầu async vẫn trả **202**. Queue: **Ready = 3, Consumers = 0**.
- Bật lại Finance → worker ghi đủ 3 khoản thu sau khoảng 0,9 s. Queue về **Ready = 0, Unacked = 0**.
- Tra 3 ID **không gửi lại**: cả 3 có, khớp payload, mỗi ID 1 dòng.
- Đổi lại: dữ liệu chỉ khớp *sau khi* Finance phục hồi (nhất quán cuối cùng).

*Hình:* `tv3/trinh-bay/anh/queue-truoc-khoi-phuc.png` (Ready 3, Consumers 0) và `queue-sau-khoi-phuc.png` (Ready 0, Consumers 1), chụp từ cùng lượt `20261205-223403`.

## Slide 2 – Xử lý lặp: at-least-once + idempotency

**Tiêu đề:** Giao lại nhiều lần, khoản thu vẫn chỉ có một

- Worker **ack sau commit**: chết giữa hai bước thì broker giao lại (thà lặp còn hơn mất).
- Thử thật: commit xong, kill worker → Ready = 1 → giao lại với `redelivered = true`, Academic chỉ gửi **1 lần** → `duplicate`.
- Khóa chính `request_id`: 5 tình huống lặp (gửi 2 lần, REST lặp, REST khác số tiền, timeout rồi gửi lại, worker chết) → **luôn 1 dòng**.
- Cùng ID khác nội dung: REST trả **409**; qua queue chỉ ghi `conflict` vào log rồi reject → cần thêm kênh phản hồi/DLQ.
- **Kết luận:** cần kết quả ngay thì dùng REST; cần chịu lỗi thì dùng MQ + idempotency.

*Hình gợi ý:* sơ đồ trình tự Academic → Broker → Worker → SQLite, đánh dấu CONFIRM, COMMIT, ACK và "khoảng hở".
