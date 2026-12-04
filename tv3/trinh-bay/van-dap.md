# 15 câu vấn đáp có thể gặp (TV3 cần trả lời được)

**1. Publisher confirm khác consumer ack thế nào?**
Confirm là broker báo cho **bên gửi** (Academic) rằng nó đã nhận và lưu thông điệp. Ack là **bên nhận** (worker) báo cho broker rằng nó đã xử lý xong, broker được phép xóa thông điệp. Confirm bảo vệ đoạn Academic → broker, ack bảo vệ đoạn broker → Finance.

**2. Tại sao ack sau commit mà không ack trước?**
Ack trước rồi chết trước commit thì thông điệp mất hẳn. Ack sau rồi chết trước ack thì thông điệp được giao lại, tức là lặp. Lặp chặn được bằng khóa chính, còn mất thì không lấy lại được.

**3. Vậy làm sao không bị tạo 2 khoản thu?**
`request_id` là khóa chính. Trong `BEGIN IMMEDIATE`, worker kiểm tra ID đã có chưa. Có rồi và cùng nội dung thì ghi `duplicate` rồi ack, không chèn thêm. Ca 6E đã chứng minh: giao lại thật sự mà vẫn 1 dòng.

**4. Sao biết lần thứ hai là "giao lại" chứ không phải Academic gửi mới?**
Lần nhận sau có `redelivered = true` và **cùng `send_id`** với lần đầu. Nếu Academic gửi mới, `send_id` sẽ khác (như ở ca 6A).

**5. Exactly-once có làm được không?**
Không làm được giữa broker và một DB riêng nếu không có giao dịch phân tán. Cách thực tế là at-least-once cộng consumer idempotent. Kết quả cuối cùng tương đương exactly-once *về dữ liệu*.

**6. Queue durable đã đủ để không mất thông điệp chưa?**
Chưa. Durable chỉ giữ *queue*. Thông điệp cũng phải persistent (`delivery_mode=2`). Broker cần volume riêng và hostname cố định để khởi động lại vẫn đọc được dữ liệu cũ (ca 5 của TV2).

**7. Khi Finance ngừng, REST trả 503 hay 504? Khác nhau thế nào?**
503 là không kết nối được, Finance tắt hẳn (ca 3: 503 sau 8 028 ms; trong Docker, gần như toàn bộ là thời gian DNS báo không có tên `finance-api`, đã đo được 8 008 ms). 504 là kết nối được nhưng Finance trả lời quá 3 giây (ca 6F). Với 504, Finance **có thể đã ghi rồi**.

**8. Academic nhận 504 thì nên làm gì?**
Không được coi là thất bại chắc chắn. Nên tra lại `GET /charges/{id}` hoặc gửi lại **cùng `request_id`**. Ca 6F: gửi lại nhận `duplicate`, vẫn 1 dòng.

**9. Cùng ID mà khác số tiền thì sao?**
REST trả 409, giữ số tiền cũ. Qua queue, Academic đã trả 202 trước, worker chỉ ghi `conflict` vào log. Đây là điểm yếu: cần queue kết quả, DLQ hoặc API trạng thái để báo lại.

**10. prefetch_count = 1 để làm gì?**
Mỗi worker chỉ giữ tối đa 1 thông điệp chưa ack. Worker chết thì chỉ 1 thông điệp phải giao lại. Ngoài ra thông điệp được xử lý lần lượt, dễ quan sát trong demo.

**11. Tính nhất quán của hai phương án khác nhau thế nào?**
REST là nhất quán mạnh: trả 201 thì khoản thu đã có. Async là nhất quán cuối cùng: trả 202 lúc khoản thu chưa có, ở ca 4 phải khoảng 37 giây sau mới có, đúng bằng thời gian Finance ngừng.

**12. Thông điệp sai định dạng thì worker làm gì?**
`basic_reject(requeue=False)`: bỏ hẳn để không lặp vô hạn, có ghi log `rejected_invalid`. Hệ thống thật nên chuyển nó vào DLQ để người xem lại.

**13. Lỗi DB tạm thời thì sao?**
`basic_nack(requeue=True)`: trả về queue để thử lại sau. Khác với lỗi dữ liệu là lỗi không bao giờ tự hết.

**14. Hai service Finance dùng chung SQLite có an toàn không?**
Cả hai gắn cùng volume `finance-data`, bật WAL và `busy_timeout`. `BEGIN IMMEDIATE` khóa ghi nên không thể cùng chèn một ID. Phạm vi demo thì đủ. Hệ thống thật nên dùng DB có server như PostgreSQL hoặc MySQL.

**15. Khi nào nên chọn đồng bộ, khi nào bất đồng bộ?**
Chọn đồng bộ khi người dùng cần kết quả ngay và chấp nhận phụ thuộc vào Finance, ví dụ kiểm tra số dư. Chọn bất đồng bộ khi yêu cầu được phép xử lý sau, cần chịu được Finance gián đoạn và cần làm mượt lúc cao điểm, ví dụ tạo khoản học phí hàng loạt đầu kỳ.
