# Kết luận: so sánh tích hợp đồng bộ và bất đồng bộ

**Không có phương án tốt hơn tuyệt đối.** REST đổi tính sẵn sàng lấy kết quả tức thì. RabbitMQ đổi độ trễ và độ phức tạp lấy khả năng chịu gián đoạn. Với nghiệp vụ tạo khoản học phí, bất đồng bộ kết hợp idempotency theo `request_id` phù hợp hơn: không mất yêu cầu và không trùng khoản thu.

| Tiêu chí | Đồng bộ (REST) | Bất đồng bộ (RabbitMQ) | Bằng chứng |
|---|---|---|---|
| Finance bình thường: thời gian đến phản hồi | *11 ms* (201) | *9 ms* (202) | Ca 1, 2 |
| Finance bình thường: thời gian đến commit | *10 ms* | *13 ms* | Ca 1, 2 |
| Finance ngừng | **503** sau *4 006 ms* (lượt demo chung: *8 009 ms*; chờ DNS Docker báo không có `finance-api`, lâu hơn timeout 3 s), yêu cầu không được ghi | **202**, 3/3 yêu cầu chờ trong queue | Ca 3 |
| Sau khi Finance phục hồi | Phải gửi lại | Tự xử lý bù, khoảng 0,9 s sau khi bật | Ca 4 |
| Tính nhất quán | Mạnh: 201 nghĩa là đã ghi | Cuối cùng: 202 nghĩa là sẽ ghi (ca 4: *khoảng 34 s* sau, bằng thời gian Finance ngừng) | Ca 2, 4 |
| Finance chậm | **504** sau *3 008 ms*, nhưng Finance vẫn ghi | Không ảnh hưởng người gọi | Ca 6F |
| Gửi lặp cùng ID | 200 `duplicate` / 409 nếu khác nội dung | `duplicate` / `conflict` rồi reject (chỉ trong log) | Ca 6A–D |
| Thành phần bị lỗi giữa chừng | Người gọi nhận lỗi và phải tự xử lý (có khi sau khi chờ lâu, xem ca 3) | Broker giao lại, consumer phải idempotent | Ca 6E |
| Báo lỗi nghiệp vụ cho bên gửi | Trực tiếp (409, 422) | Gián tiếp, cần thêm kênh phản hồi hoặc DLQ | Ca 6D |
| Độ phức tạp | Thấp: 2 service | Cao hơn: thêm broker, worker, confirm, ack, persistence | — |

*Số in nghiêng lấy từ lượt chạy mã nguồn chung của nhóm bằng Docker Compose ngày 05/12/2026 (`tv3/bao-cao/bang-doi-chieu-id.md`). Ở mức vài chục ms, chênh lệch giữa REST và async chỉ là dao động giữa các lần chạy, không phải kết luận.*
