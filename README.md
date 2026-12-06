# Chủ đề 06 – So sánh tích hợp đồng bộ và bất đồng bộ thông qua Middleware

Học phần Nhập môn Tích hợp Hệ thống. Academic gửi yêu cầu tạo khoản học phí sang Finance theo hai cách:
1. **Đồng bộ:** `POST /sync/tuition` gọi thẳng REST `POST /charges` của Finance và chờ kết quả.
2. **Bất đồng bộ:** `POST /async/tuition` gửi thông điệp vào queue `tuition.create` của RabbitMQ. Finance Worker nhận và ghi khoản thu.

## Cấu trúc repo
| Thư mục | Nội dung |
|---|---|
| [`chu-de-06/`](chu-de-06/) | **Mã nguồn chung của nhóm** (Compose project `tuition-middleware`): `app/`, `compose.yaml`, `demo/run.py`, `evidence/`. Xem [`chu-de-06/README.md`](chu-de-06/README.md). |
| [`tv3/`](tv3/) | Phần việc của TV3: script kiểm thử, bằng chứng, báo cáo, trình bày. Xem [`tv3/README.md`](tv3/README.md). |

## Chạy nhanh
```
cd chu-de-06
docker compose up -d --build
docker compose ps            # đủ 4 service: academic, finance-api, finance-worker, rabbitmq
python demo/run.py           # 6 ca kiểm thử, bằng chứng trong evidence/<mã lượt>/
```
- Academic: http://localhost:8000/docs
- Finance: http://localhost:8001/docs
- RabbitMQ: http://localhost:15672 (tài khoản `tuition_demo` / `local_demo_only`), queue `tuition.create`

Script TV3 chạy từ gốc repo, xem [`tv3/README.md`](tv3/README.md). Không chạy script TV3 cùng lúc với `demo/run.py`.
