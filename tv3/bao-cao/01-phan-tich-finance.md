# 1. Phân tích Finance: tra cứu khoản thu và quy tắc trùng ID (TV3 – 02/12)

Finance lưu mỗi khoản thu thành **một dòng duy nhất theo `request_id`**. Mọi lần gửi lặp, dù qua REST hay RabbitMQ, đều được nhận ra nhờ khóa chính này.

## 1.1. Bảng dữ liệu
Tệp `app/database.py`, bảng `charges`:

| Cột | Ý nghĩa |
|---|---|
| `request_id` | **Khóa chính** (dòng 11). Mã yêu cầu do Academic sinh ra. |
| `student_id`, `semester`, `amount_vnd` | Nội dung nghiệp vụ. `amount_vnd > 0` (CHECK). |
| `channel` | Kênh đã tạo dòng: `rest` hoặc `mq`. |
| `send_id` | Lần gửi đã tạo dòng. Cùng `request_id` gửi 2 lần sẽ có 2 `send_id` khác nhau. |
| `received_at` | Lúc Finance nhận yêu cầu. |
| `processed_at` | Lúc giao dịch **COMMIT** xong. |

Hai service `finance-api` và `finance-worker` mở **cùng một tệp** `/data/finance.db`. Tệp này nằm trên volume `finance-data` mà `compose.yaml` gắn cho cả hai.

## 1.2. Cách tra khoản thu
- `GET /charges/{request_id}` (`app/finance.py` dòng 58–63). Câu lệnh: `SELECT * FROM charges WHERE request_id = ?`.
- Có bản ghi thì trả **200** kèm đủ các cột ở trên.
- Không có thì trả **404** `{"status": "not_found"}` (dòng 62).
- Thêm `GET /charges?prefix=TV3-` để liệt kê theo tiền tố, dùng khi đối chiếu.

## 1.3. Quy tắc trùng ID
Hàm `create_charge` (`app/database.py` dòng 41–75) dùng chung cho REST và Worker:

1. `BEGIN IMMEDIATE` (dòng 52): khóa ghi ngay từ đầu, nên API và Worker không thể cùng chèn một ID.
2. Tìm `request_id`:
   - **Chưa có**: `INSERT`, rồi `COMMIT` (dòng 63–68). Kết quả là `created`.
   - **Đã có, cùng nội dung** (so `student_id`, `semester`, `amount_vnd`; dòng 59): không ghi gì. Kết quả là `duplicate`.
   - **Đã có, khác nội dung**: không ghi gì. Kết quả là `conflict`.

| Tình huống | REST (`POST /charges`) | RabbitMQ (worker) |
|---|---|---|
| ID mới | 201 `created` | log `created`, ack |
| Cùng ID, cùng nội dung | 200 `duplicate`, trả lại khoản thu cũ (dòng 49) | log `duplicate`, ack |
| Cùng ID, khác nội dung | **409** `conflict` (dòng 51) | log `conflict`, ack, không sửa dữ liệu |
| Payload sai (vd. số tiền âm) | 422 (Pydantic) | `basic_reject(requeue=False)` (worker dòng 32) |
| Lỗi DB tạm thời | 503 | `basic_nack(requeue=True)` để thử lại (worker dòng 42) |

## 1.4. Điểm confirm và điểm ack
- **Publisher confirm** (Academic → broker): `app/broker.py` dòng 31 bật `confirm_delivery()`. Thông điệp gửi đi có `delivery_mode=2` (dòng 39) và `mandatory=True` (dòng 43). Academic chỉ trả **202** sau khi broker xác nhận đã nhận và đã định tuyến vào queue durable.
- **Consumer ack** (worker → broker): `app/worker.py` dùng `auto_ack=False` (dòng 64) và `prefetch_count=1` (dòng 63). Lệnh `basic_ack` (dòng 51) đứng **sau** `create_charge`, tức là sau khi đã COMMIT.

```mermaid
sequenceDiagram
    participant A as Academic
    participant B as RabbitMQ (tuition.create)
    participant W as Finance Worker
    participant D as SQLite (charges)
    Note over A,D: Luồng bất đồng bộ
    A->>B: publish (persistent, mandatory)
    B-->>A: CONFIRM
    A-->>A: trả 202 cho người gọi
    B->>W: deliver (auto_ack=False)
    W->>D: BEGIN IMMEDIATE, INSERT, COMMIT
    W->>B: ACK (sau commit)
    Note over A,D: Luồng đồng bộ
    A->>W: (finance-api) POST /charges
    W->>D: BEGIN IMMEDIATE, INSERT, COMMIT
    W-->>A: 201
```

**Điểm quan trọng:** giữa COMMIT và ACK có một khoảng hở. Nếu worker chết đúng lúc đó, RabbitMQ sẽ giao lại thông điệp. Khóa chính `request_id` giúp lần giao lại chỉ ra `duplicate`, không tạo thêm khoản thu. Ca 6E đã chứng minh điều này bằng thực nghiệm.
