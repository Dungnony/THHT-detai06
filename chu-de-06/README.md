# Chủ đề 06 — Tạo khoản học phí bằng REST và RabbitMQ

Gửi cùng một loại yêu cầu từ Academic sang Finance. Luồng REST trả kết quả ghi SQLite. Luồng RabbitMQ trả kết quả tiếp nhận của broker, sau đó worker mới ghi khoản thu. Mỗi yêu cầu có một request_id để ghép log gửi, nhận và xử lý.

## Chạy bằng Docker

Cần Docker Desktop hoặc Docker Engine với Docker Compose v2, khoảng 2 CPU, 4 GB RAM và kết nối Internet cho lần tải image đầu tiên. Mở terminal trong thư mục chứa compose.yaml và chạy:

~~~sh
docker compose up -d --build
docker compose ps
~~~

| Chức năng | Địa chỉ |
|---|---|
| Gửi yêu cầu bằng Swagger UI | http://localhost:8000/docs |
| Tra cứu khoản thu bằng Swagger UI | http://localhost:8001/docs |
| Xem queue tuition.create | http://localhost:15672 |

RabbitMQ UI dùng tài khoản mặc định cho demo **tuition_demo / local_demo_only**. Có thể sao chép .env.example thành .env và chỉnh thông tin trước lần khởi tạo broker đầu tiên. Các cổng công bố chỉ lắng nghe ở máy chạy Docker. Swagger UI cần mạng để tải tài nguyên giao diện mặc định của FastAPI. Các API và script demo có thể dùng trực tiếp sau khi đã build image.

## Thử bằng tay

Trong Swagger của Academic, chọn POST /sync/tuition → **Try it out**, dán mẫu sau rồi bấm **Execute**.

~~~json
{"request_id":"S-01","student_id":"SV001","semester":"2026-1","amount_vnd":1500000}
~~~

1. Với ID mới, REST trả 201. Mở GET /charges/{request_id} tại Finance và tra S-01. Gửi lại đúng nội dung trả 200 với trạng thái duplicate. Giữ ID và đổi số tiền trả 409.
2. Đổi ID thành A-01 và gửi qua POST /async/tuition. Kết quả 202 chỉ xác nhận broker đã nhận và định tuyến. Tra cứu A-01 ở Finance sau khi worker xử lý.
3. Chạy lệnh dừng hai tiến trình Finance. Gửi một ID mới qua REST để quan sát 503 (hoặc 504 nếu hết thời gian chờ). Gửi ba ID mới qua async. Tại RabbitMQ UI, mở **Queues and Streams → tuition.create**, đợi bảng cập nhật và chụp Ready = 3, Consumers = 0 nếu queue ban đầu trống.
4. Bật lại Finance và tra cứu cả ba ID. Chụp Ready = 0, Unacked = 0 và kết quả tra cứu ba khoản thu.

~~~sh
docker compose stop finance-api finance-worker
# Gửi yêu cầu, xem queue và chụp màn hình trước khi tiếp tục.
docker compose start finance-api finance-worker
docker compose logs --since=5m academic finance-api finance-worker
~~~

## Demo tự động và thu bằng chứng

Khởi động stack trước, dùng một worker và queue trống. Chạy từ terminal trên máy có Docker CLI và Python 3 (script chỉ dùng thư viện chuẩn):

~~~sh
python demo/run.py
~~~

Trên macOS/Linux có thể dùng python3, trên Windows có thể dùng py. Script điều khiển stack của thư mục bài tập, tạm dừng các service trong lúc chạy. Mỗi lượt tạo bộ ID mới và giữ các khoản thu để nhóm tra cứu lại.

| Ca | Điều script kiểm tra |
|---|---|
| 1. REST bình thường | 201 và dữ liệu được ghi đúng |
| 2. Async bình thường | 202 và khoản thu xuất hiện sau khi xử lý |
| 3. Finance dừng | Lỗi REST, ba phản hồi 202, ba thông điệp chờ, không có consumer |
| 4. Finance phục hồi | Ba khoản thu tra được và queue xử lý hết |
| 5. Broker khởi động lại | Một thông điệp còn chờ sau khi restart RabbitMQ, sau đó worker ghi được khoản thu |
| 6. Gửi trùng | Hai lần gửi cùng ID, một sự kiện created và một sự kiện duplicate |

Kết quả ở evidence/<mã-lượt-chạy>/results.json và events.log. Tìm theo request_id. So sánh thời gian phản hồi bằng response_at trừ sent_at; thời gian đến khi xử lý xong bằng processed_at trừ sent_at của lần gửi tương ứng. Trường processed_at xuất hiện trong log Finance sau commit. Các mốc dùng UTC đến mili giây. Kết quả 504 hoặc mất kết nối khi đang xác nhận gửi có thể để lại trạng thái chưa rõ: tra theo ID và giữ nguyên ID nếu thử lại.

## Kiến trúc và cấu hình

| Tệp | Vai trò |
|---|---|
| app/academic.py | API gửi REST, publish và ghi log phản hồi |
| app/finance.py | API tạo, tra cứu khoản thu |
| app/worker.py | Consumer, manual ack sau khi giao dịch đã commit, kết nối lại sau lỗi |
| app/database.py | Hàm ghi chung và khóa chính SQLite bảo vệ request_id khi có nhiều yêu cầu đồng thời |
| app/broker.py | Queue durable, thông điệp persistent, publisher confirm và mandatory routing |
| app/common.py | Schema dữ liệu và log JSON |
| compose.yaml, Dockerfile | Image ứng dụng dùng chung, bốn service và hai volume |

Finance API và worker dùng chung finance_data:/data. RabbitMQ dùng rabbitmq_data:/var/lib/rabbitmq với hostname ổn định. Worker xử lý lần lượt với prefetch_count=1. Khi mất kết nối sau commit và trước ack, broker có thể giao lại thông điệp. Cùng request_id và cùng nội dung chỉ tạo một dòng. Dữ liệu sai schema hoặc xung đột ID được ghi log rồi reject, không đưa lại vào queue. Lỗi SQLite tạm thời khiến worker đóng kết nối và thử lại sau 2 giây, để thông điệp chưa ack được giao lại.

HTTP_TIMEOUT_SECONDS mặc định 3. Academic gọi http://finance-api:8000 trong mạng Compose. Worker và publisher dùng rabbitmq:5672. SQLite lưu ở /data/finance.db. Hệ thống dành cho demo trên một máy.

Dừng bài tập và giữ dữ liệu bằng lệnh:

~~~sh
docker compose down
~~~
