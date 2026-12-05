# 1. Phân tích Finance: tra cứu khoản thu và quy tắc trùng ID (TV3)

Phân tích theo **mã nguồn chung của nhóm** (thư mục `chu-de-06/`). Finance lưu mỗi khoản thu thành **một dòng duy nhất theo `request_id`**. Mọi lần gửi lặp, dù qua REST hay RabbitMQ, đều được nhận ra nhờ khóa chính này.

## 1.1. Bảng dữ liệu
Tệp `chu-de-06/app/database.py` dòng 20–23, bảng `charges`:

| Cột | Ý nghĩa |
|---|---|
| `request_id` | **Khóa chính**. Mã yêu cầu do Academic sinh ra (regex `^[A-Za-z0-9_-]{1,64}$`, `app/common.py`). |
| `student_id`, `semester`, `amount_vnd` | Nội dung nghiệp vụ. `amount_vnd > 0` được kiểm ở model `Tuition` (Pydantic, strict, cấm trường thừa). |
| `source` | Kênh đã tạo dòng: `rest` hoặc `amqp`. |
| `received_at` | Lúc Finance nhận yêu cầu. |
| `created_at` | Lúc chạy lệnh `INSERT` (trước COMMIT). |

Bảng **không có cột `processed_at`**. Thời điểm COMMIT xong chỉ có trong log JSON: sự kiện `created`/`duplicate` mang trường `processed_at`, ghi **sau** khi khối `with db` đã commit (dòng 45–46). Các script TV3 đọc trường này từ `docker compose logs`. Mọi mốc thời gian của mã chung theo **UTC**.

Hai service `finance-api` và `finance-worker` mở **cùng một tệp** `/data/finance.db` trên volume `finance_data` (`compose.yaml` dòng 28 và 38).

## 1.2. Cách tra khoản thu
- `GET /charges/{request_id}` (`app/finance.py` dòng 35–40). Câu lệnh: `SELECT * FROM charges WHERE request_id=?`.
- Có bản ghi thì trả **200** kèm đủ các cột ở trên.
- Không có thì trả **404** `{"detail": "Chưa tìm thấy khoản thu"}`.
- Mã chung không có API liệt kê theo tiền tố, nên script TV3 tra từng ID và đếm dòng bằng `sqlite3` trong container `finance-api`.

## 1.3. Quy tắc trùng ID
Hàm `record()` (`app/database.py` dòng 32–47) dùng chung cho REST và Worker:

1. `INSERT ... ON CONFLICT(request_id) DO NOTHING` (dòng 35–38). SQLite chèn nguyên tử theo khóa chính, nên API và Worker không thể cùng tạo hai dòng cho một ID.
2. Đọc lại dòng theo `request_id` và so 4 trường của payload (dòng 39–41):
   - **Khác nội dung**: log `conflict`, ném `Conflict`. Không ghi gì.
   - **Cùng nội dung**: `rowcount = 1` thì là `created`, `rowcount = 0` thì là `duplicate` (dòng 44).
3. Ra khỏi khối `with db` thì COMMIT, sau đó mới log `created`/`duplicate` kèm `processed_at`.

| Tình huống | REST (`POST /charges`) | RabbitMQ (worker) |
|---|---|---|
| ID mới | **201** `{"status":"created","charge":…}` | log `created`, `basic_ack` |
| Cùng ID, cùng nội dung | **200** `{"status":"duplicate"}`, trả lại khoản thu cũ | log `duplicate`, `basic_ack` |
| Cùng ID, khác nội dung | **409** "request_id đã được dùng với dữ liệu khác" | log `conflict` rồi `rejected`, `basic_reject(requeue=False)`, không sửa dữ liệu |
| Payload sai (vd. số tiền âm) | 422 (Pydantic) | log `rejected`, `basic_reject(requeue=False)` (`app/worker.py` dòng 19–22) |
| Lỗi DB tạm thời (theo mã, chưa thử) | Không bắt riêng, FastAPI trả 500 | Ngoại lệ thoát vòng consume, kết nối đóng, thông điệp chưa ack quay lại queue, worker kết nối lại sau 2 giây (dòng 37–39) |

## 1.4. Điểm confirm và điểm ack
- **Publisher confirm** (Academic → broker): `app/broker.py` dòng 24 bật `confirm_delivery()`. Thông điệp có `delivery_mode=2`, `mandatory=True`, `message_id=request_id` (dòng 25–28). Queue `tuition.create` khai báo `durable=True` (dòng 17). Academic chỉ trả **202** kèm `confirmed_at` sau khi broker xác nhận. Publish lỗi thì trả 503.
- **Consumer ack** (worker → broker): `app/worker.py` dùng `auto_ack=False` (dòng 34) và `prefetch_count=1` (dòng 33). Lệnh `basic_ack` (dòng 23) đứng **sau** `database.record`, tức là sau khi đã COMMIT.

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
    W->>D: INSERT ... ON CONFLICT DO NOTHING, COMMIT
    W->>B: ACK (sau commit)
    Note over A,D: Luồng đồng bộ
    A->>W: (finance-api) POST /charges
    W->>D: INSERT ... ON CONFLICT DO NOTHING, COMMIT
    W-->>A: 201
```

**Điểm quan trọng:** giữa COMMIT và ACK có một khoảng hở. Nếu worker chết đúng lúc đó, RabbitMQ sẽ giao lại thông điệp. Khóa chính `request_id` giúp lần giao lại chỉ ra `duplicate`, không tạo thêm khoản thu. Ca 6E đã chứng minh điều này bằng thực nghiệm.
