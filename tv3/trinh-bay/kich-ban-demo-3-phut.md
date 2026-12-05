# Kịch bản demo 3 phút của TV3 (08/12)

**Chuẩn bị trước giờ trình bày:**
- Trong thư mục mã chung `chu-de-06/chu-de-06`, chạy `docker compose up -d`. Mở sẵn 3 tab: http://127.0.0.1:15672 (queue `tuition.create`), http://127.0.0.1:8001/docs, terminal ở **gốc repo** (nơi có thư mục `tv3/`).
- TV2 vừa trình bày xong 3 thông điệp đang chờ: Finance đang dừng, Ready = 3. TV3 nối tiếp từ đây.
- Có sẵn tệp `tv3/ids-ca3.json` chứa 3 ID TV1 đã gửi.
- **Phương án dự phòng:** nếu demo nối tiếp bị lỗi, chạy `python tv3/scripts/ca4_khoi_phuc.py` (tự làm lại cả ca 3 và 4, dưới 1 phút).

| Thời gian | Nói | Làm |
|---|---|---|
| 0:00–0:20 | "Finance đang dừng. Queue đang giữ 3 yêu cầu, Ready = 3, không có consumer. Em sẽ bật lại Finance và **không gửi lại** gì cả." | Chỉ vào Management UI: Ready 3, Consumers 0. |
| 0:20–0:50 | "Bật lại hai service Finance. Worker kết nối vào queue và nhận lần lượt từng thông điệp, mỗi lần một cái vì prefetch = 1." | `docker compose -f chu-de-06/compose.yaml start finance-api finance-worker`. Đợi UI chuyển Ready 0, Consumers 1. |
| 0:50–1:20 | "Tra 3 ID mà TV1 đã gửi lúc Finance còn dừng: cả 3 đều có, đúng số tiền và học kỳ." | `python tv3/scripts/ca4_khoi_phuc.py --ids-file tv3/ids-ca3.json` (hoặc GET từng ID trên Swagger). |
| 1:20–2:15 | "Câu hỏi là thông điệp có bị xử lý hai lần không. Worker ack **sau** khi commit. Nếu nó chết giữa hai bước, RabbitMQ giao lại. Em đã thử thật: commit xong thì kill worker, thông điệp quay về queue, worker mới nhận lại với redelivered = true, trong khi Academic chỉ gửi đúng 1 lần. Nhờ khóa chính request_id, lần sau chỉ ghi duplicate, vẫn đúng 1 dòng." | Mở `tv3/bang-chung/06-ca6-xu-ly-lap/20261205-223251/results.json`, mục `E_sap_giua_commit_va_ack.log_worker`: chỉ hai lần `received` (redelivered = false rồi true), kết quả lần lượt là `created` rồi `duplicate`. (Nếu còn thời gian thì chạy phần A: `python tv3/scripts/ca6_xu_ly_lap.py`, khoảng 10 giây.) |
| 2:15–2:40 | "Ở REST cũng có lặp: Academic timeout trả 504 nhưng Finance vẫn ghi. Nếu gửi lại cùng ID thì nhận duplicate, không bị tính phí hai lần. Cùng ID mà khác số tiền thì trả 409." | Chỉ bảng phần F và B trong `bang-doi-chieu-id.md`. |
| 2:40–3:00 | **Kết luận:** "Đồng bộ cho kết quả ngay và nhất quán mạnh, nhưng hỏng theo Finance. Bất đồng bộ chịu được gián đoạn, đổi lại là trễ và phải chống lặp. Trong bài này, MQ cộng idempotency theo request_id là đủ để không mất và không trùng khoản thu." | Mở `tv3/trinh-bay/ket-luan.md` (bảng so sánh). |
