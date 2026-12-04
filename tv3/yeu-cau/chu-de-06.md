# Chủ đề 06. So sánh tích hợp đồng bộ và bất đồng bộ thông qua Middleware

## 1. Mục tiêu và kiến thức cần trình bày
Middleware; tích hợp đồng bộ/bất đồng bộ; Request–Response, Message-Oriented Middleware; tính sẵn sàng, xác nhận xử lý, lưu thông điệp bền vững, tính nhất quán và cơ chế xử lý lỗi.

## 2. Bài toán và yêu cầu thực hiện
Xây dựng hai cách truyền yêu cầu tạo khoản học phí từ Academic sang Finance:
(i) gọi REST API trực tiếp và nhận phản hồi;
(ii) gửi thông điệp qua RabbitMQ để Finance Consumer xử lý.
Thử nghiệm Finance hoạt động bình thường và Finance tạm ngừng rồi khởi động lại. Cấu hình queue/message persistence và acknowledgement phù hợp với phạm vi demo.

## 3. Sản phẩm và kết quả cần đạt
Lưu thời điểm gửi, tiếp nhận và xử lý, trạng thái phản hồi hoặc thông điệp; minh họa yêu cầu tồn tại khi Finance gián đoạn trong phương án bất đồng bộ đã cấu hình; thảo luận trường hợp thông điệp được xử lý lặp.

## Mã nguồn và cách chạy (từ file Excel của nhóm)
| Hạng mục | Thao tác |
|---|---|
| Khởi động | Giải nén mã nguồn, mở terminal trong `chu-de-06`, chạy `docker compose up -d --build`. Cần Docker Compose v2. |
| Gửi và tra cứu | Academic: http://localhost:8000/docs. Finance: http://localhost:8001/docs. Dùng cùng `request_id` để đối chiếu phản hồi và khoản thu. |
| Theo dõi queue | http://localhost:15672 • Tài khoản demo `tuition_demo` / `local_demo_only`. Mở queue `tuition.create`. |
| Chạy sáu ca kiểm thử | Khi queue trống và có một worker, chạy `python demo/run.py`. Mở `evidence/<mã lượt>/results.json` và `events.log`. |
| Phạm vi xác minh | Sáu ca đã được kiểm tra với dịch vụ chạy trực tiếp và RabbitMQ thật. Cấu hình Compose đã kiểm tra cú pháp. Nhóm cần chạy lại trên máy Docker để ghi kết quả demo. |
