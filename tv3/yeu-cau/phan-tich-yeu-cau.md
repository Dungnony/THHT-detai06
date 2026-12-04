# Phân tích yêu cầu tạo khoản học phí

| Mã | Yêu cầu | Xử lý trong mã nguồn | Tiêu chí nghiệm thu |
|---|---|---|---|
| YC01 | Hợp đồng dữ liệu | Academic nhận request_id, student_id, semester và amount_vnd nguyên dương. Schema dùng chung trong app/common.py. | Payload hợp lệ đến được Finance. Số tiền âm trả 422 và không tạo khoản thu. |
| YC02 | Tạo khoản thu đồng bộ | POST /sync/tuition gọi POST /charges và chờ giao dịch SQLite hoàn tất. | Ca 1: ID mới trả 201. GET /charges/{request_id} trả đúng sinh viên, học kỳ và số tiền. |
| YC03 | Tiếp nhận bất đồng bộ | POST /async/tuition gửi vào tuition.create, bật xác nhận của broker và kiểm tra định tuyến. | Ca 2: trả 202, sau đó tìm được log created và khoản thu cùng ID. |
| YC04 | Finance gián đoạn | Dừng cả finance-api và finance-worker. Broker tiếp tục tiếp nhận yêu cầu. | Ca 3: REST trả 503 hoặc 504 tùy lỗi. Ba lần gửi async trả 202. Khi queue ban đầu trống, Ready = 3 và Consumers = 0. |
| YC05 | Khôi phục xử lý | Bật lại hai service Finance. Worker nhận ba thông điệp đã chờ từ ca 3. | Ca 4: tra đủ ba ID mà không gửi lại. Ready = 0 và Unacked = 0 khi xử lý xong. |
| YC06 | Lưu thông điệp bền vững | Queue durable, message delivery_mode=2, broker có volume riêng và hostname ổn định. | Ca 5: một thông điệp vẫn chờ sau khi restart broker và được ghi khi worker chạy lại. |
| YC07 | Xác nhận sau ghi và chống trùng | Worker ack sau commit. Khóa chính request_id bảo vệ khoản thu. Cùng ID nhưng khác nội dung được ghi nhận là xung đột. | Ca 6: gửi hai lần cùng payload qua queue, thu được một dòng, một log created và một duplicate. REST trả 409 nếu cùng ID nhưng khác dữ liệu. |
| YC08 | Đo và đối chiếu hai luồng | Academic ghi sent_at, response_at và confirmed_at khi publish thành công. Finance ghi received_at, processed_at. | Ghép log theo ID và lần gửi. Tính riêng thời gian đến phản hồi và đến commit từ cùng sent_at. |
| YC09 | Triển khai bằng Docker | Một compose.yaml dựng academic, finance-api, finance-worker và rabbitmq. Hai service Finance dùng chung volume dữ liệu. | docker compose ps hiện đủ bốn service đang chạy. Nhóm chạy demo/run.py và lưu bằng chứng của cả sáu ca. |
