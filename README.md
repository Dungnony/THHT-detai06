# Chủ đề 06 – So sánh tích hợp đồng bộ và bất đồng bộ thông qua Middleware

> **BẢN CŨ – CHỈ ĐỂ THAM KHẢO.** Hệ thống ở gốc repo (`app/`, `compose.yaml`, `Dockerfile`, `demo/`, `dev/`, `evidence/`) là bản TV3 **dựng lại** trong lúc chưa có mã của nhóm, dùng cho các lượt thử ngày 03–04/12/2026.
> Từ 05/12/2026, hệ thống chính thức là **mã nguồn chung của nhóm trong thư mục [`chu-de-06/`](chu-de-06/)**. Các script và số liệu của TV3 (`tv3/`) đều chạy trên mã chung. Bằng chứng TV3 ngày 03–04/12 trong `tv3/bang-chung/` thuộc bản cũ này.

Academic gửi yêu cầu tạo khoản học phí sang Finance theo hai cách:
1. **Đồng bộ:** `POST /sync/tuition` gọi thẳng REST `POST /charges` của Finance và chờ kết quả.
2. **Bất đồng bộ:** `POST /async/tuition` gửi thông điệp vào queue `tuition.create` của RabbitMQ. Finance Worker nhận và ghi khoản thu.

```
            ┌───────────── REST (đồng bộ) ─────────────┐
Academic ───┤                                          ├──> finance-api ───┐
 :8000      └─> RabbitMQ (tuition.create) ──> finance-worker ──────────────┴─> SQLite (volume finance-data)
                 :5672 / :15672
```

## Cấu trúc
| Tệp | Vai trò |
|---|---|
| `app/common.py` | Hợp đồng dữ liệu `TuitionRequest` (4 trường), giờ VN, ghi log JSON |
| `app/academic.py` | Hai endpoint gửi; ghi `sent_at`, `response_at`, `confirmed_at` |
| `app/broker.py` | Publish có confirm, `mandatory`, queue durable, `delivery_mode=2` |
| `app/finance.py` | `POST /charges`, `GET /charges/{request_id}`, `GET /charges?prefix=` |
| `app/worker.py` | Consumer `prefetch=1`, **ack sau commit** |
| `app/database.py` | Bảng `charges`, khóa chính `request_id`, quy tắc created / duplicate / conflict |
| `compose.yaml` | 4 service: academic, finance-api, finance-worker, rabbitmq |
| `demo/run.py` | Chạy tự động 6 ca, lưu `evidence/<mã lượt>/` |
| `tv3/` | Phần việc của TV3: script, bằng chứng, báo cáo, trình bày |
| `dev/local_stack.py` | Chạy không cần Docker (Linux + rabbitmq-server). Chỉ dùng để kiểm thử |

## Chạy bằng Docker
Cần Docker Desktop (Windows/macOS) hoặc Docker Engine với Compose v2.

```
docker compose up -d --build
docker compose ps            # đủ 4 service
```
- Academic: http://localhost:8000/docs
- Finance: http://localhost:8001/docs
- RabbitMQ: http://localhost:15672 (tài khoản `tuition_demo` / `local_demo_only`), queue `tuition.create`
- Log JSON của từng service nằm trong thư mục `logs/`

Payload mẫu:
```json
{"request_id": "REQ-0001", "student_id": "SV000001", "semester": "2026-1", "amount_vnd": 12000000}
```

Chạy 6 ca kiểm thử khi queue trống và có đúng 1 worker:
```
python demo/run.py
```

## Mã phản hồi
| Endpoint | Mã | Ý nghĩa |
|---|---|---|
| `/sync/tuition` | 201 / 200 / 409 / 422 | Tạo mới / trùng cùng nội dung / trùng khác nội dung / payload sai |
| `/sync/tuition` | 503 / 504 | Không kết nối được Finance / Finance quá 3 giây (`FINANCE_TIMEOUT`) |
| `/async/tuition` | 202 / 503 / 502 | Broker đã xác nhận / không kết nối broker / broker từ chối |
| `GET /charges/{id}` | 200 / 404 | Có / không có |

## Biến môi trường dùng cho demo
| Biến | Service | Mặc định | Dùng khi |
|---|---|---|---|
| `FINANCE_DELAY_SECONDS` | finance-api | 0 | Làm Finance chậm để thử 504 |
| `ACK_DELAY_SECONDS` | finance-worker | 0 | Chờ giữa COMMIT và ACK để thử worker chết, thông điệp bị giao lại |

Ví dụ (PowerShell): `$env:ACK_DELAY_SECONDS=20; docker compose up -d --force-recreate finance-worker`.

## Đã kiểm thử
Ngày 03/12/2026 trên RabbitMQ 3.12 thật (service chạy dạng tiến trình bằng `dev/local_stack.py`): `demo/run.py --local` đạt 6/6 ca và các script TV3 đạt toàn bộ tiêu chí. `compose.yaml` đã được kiểm tra bằng `docker compose config`.

Ngày 04/12/2026 bằng **Docker Compose** (Docker Desktop trên Windows): `docker compose up -d --build` chạy được ngay, không phải sửa gì. `python demo/run.py` đạt 6/6 ca. Các script TV3 đạt toàn bộ tiêu chí (triển khai 6/6, đối chiếu 4/4, ca 3+4 9/9, ca 6 15/15).

Lưu ý khi chạy bằng Docker: lúc `finance-api` dừng, `/sync/tuition` trả 503 sau khoảng **8 giây** chứ không phải 3 giây. Nguyên nhân là DNS nội bộ của Docker mất khoảng 8 giây mới báo không có tên `finance-api`, và bước này nằm ngoài `FINANCE_TIMEOUT`.
