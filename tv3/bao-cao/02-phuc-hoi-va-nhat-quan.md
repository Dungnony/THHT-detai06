# 2. Phục hồi xử lý và nhất quán dữ liệu (phần của TV3)

**Kết luận:** khi Finance ngừng, phương án bất đồng bộ không mất yêu cầu nào. Ba yêu cầu chờ trong queue và được ghi đủ khi Finance chạy lại. Cách xử lý "ack sau commit" khiến một thông điệp có thể bị xử lý lặp, nhưng khóa chính `request_id` đảm bảo mỗi yêu cầu chỉ tạo đúng một khoản thu. Điều này đúng ở cả 5 tình huống lặp đã thử.

> Số liệu dưới đây (in nghiêng) lấy từ lượt chạy **mã nguồn chung của nhóm** (`chu-de-06/`) bằng Docker Compose ngày 05/12/2026 (Docker Desktop trên Windows, RabbitMQ 4.4.1). Bằng chứng: `tv3/bang-chung/05-ca4-khoi-phuc/20261205-223403/` (kèm 2 ảnh Management UI) và `tv3/bang-chung/06-ca6-xu-ly-lap/20261205-225037/`. Log của mã chung ghi giờ UTC; bảng dưới đổi sang giờ Việt Nam (UTC+7). Nếu chạy lại, chạy `tv3/scripts/tong_hop.py` rồi sửa các số in nghiêng cho khớp.

## 2.1. Kiến thức nền

| Khái niệm | Nội dung | Thể hiện trong demo |
|---|---|---|
| Tính sẵn sàng (availability) | Bên gửi vẫn làm việc được khi bên nhận ngừng. | REST phụ thuộc Finance: Finance ngừng thì REST lỗi (ca 3: 503 sau khoảng 4 giây). Async chỉ phụ thuộc broker: Finance ngừng vẫn trả 202. |
| Nhất quán mạnh | Khi trả lời xong thì dữ liệu đã ghi. | REST trả 201 *sau khi* Finance COMMIT. |
| Nhất quán cuối cùng (eventual consistency) | Trả lời trước, dữ liệu ghi sau. Trong một khoảng thời gian hai bên chưa khớp. | Async trả 202 khi broker nhận. Khoản thu xuất hiện sau, nhanh nhất vài ms, chậm nhất là khi Finance chạy lại. |
| At-least-once delivery | Broker đảm bảo giao **ít nhất** một lần, nên có thể giao hơn một lần. | Kết hợp của publisher confirm, queue durable, message persistent và manual ack. |
| Ack sau commit | Chỉ báo "đã xong" cho broker sau khi dữ liệu đã an toàn trong DB. | `app/worker.py`: `basic_ack` đứng sau `database.record`. |
| Idempotency | Xử lý một yêu cầu nhiều lần vẫn cho đúng một kết quả. | Khóa chính `request_id`. Lần sau ra `duplicate`, không tạo thêm. |
| Trùng và xung đột | Trùng là cùng ID, cùng nội dung: bỏ qua an toàn. Xung đột là cùng ID, khác nội dung: dữ liệu có vấn đề, cần người xem. | REST trả 409. Worker ghi log `conflict` rồi reject thông điệp (không đưa lại queue). |

**Vì sao chọn "ack sau commit" chứ không phải "ack trước commit":**
- Ack trước commit: nếu worker chết sau ack nhưng trước commit, thông điệp **mất hẳn**. Đó là at-most-once, sai về nghiệp vụ tài chính.
- Ack sau commit: nếu worker chết sau commit nhưng trước ack, thông điệp được **giao lại**. Đó là at-least-once. Thông điệp bị lặp, nhưng lặp thì chặn được bằng idempotency, còn mất thì không lấy lại được.
- Exactly-once thật sự đòi hỏi giao dịch phân tán giữa broker và DB. Vì vậy cách thực tế là **at-least-once + idempotent consumer**.

## 2.2. Ca 3 và ca 4: Finance gián đoạn rồi phục hồi

Script: `tv3/scripts/ca4_khoi_phuc.py --cho-chup-anh 25`. Bằng chứng: `tv3/bang-chung/05-ca4-khoi-phuc/20261205-223403/`. Kết quả **9/9 tiêu chí đạt**.

| Bước | Thời điểm | Kết quả |
|---|---|---|
| Dừng `finance-api` và `finance-worker` | *22:33:11.009* | — |
| Gửi 1 yêu cầu REST | *22:33:16.102* | **503** "Không kết nối được Finance" sau *4 006 ms* (Academic đo, `response_at − sent_at`) |
| Gửi 3 yêu cầu async | *22:33:20.136 – .186* | Cả 3 trả **202**, có `confirmed_at` (7–11 ms sau `sent_at`) |
| Xem queue | *22:33:26.291* | **Ready = 3, Unacked = 0, Consumers = 0** |
| Chụp Management UI, dừng 25 giây trước khi bật lại | *22:33:28* | Ảnh `queue-truoc-khoi-phuc.png` |
| Tra cứu khi Finance dừng | — | Không kết nối được (cổng 8001 đóng) |
| Bật lại Finance | *22:33:53.312* | — |
| Worker ghi 3 khoản thu | *22:33:54.242 – .249* | Khoảng 0,9 giây sau khi bật lại |
| Xem queue | *22:34:01.026* | **Ready = 0, Unacked = 0, Consumers = 1** |
| Chụp Management UI | *22:34:03* | Ảnh `queue-sau-khoi-phuc.png` |
| Tra 3 ID, **không gửi lại** | — | Cả 3 trả 200, khớp payload, mỗi ID 1 dòng |

Thời gian từ lúc gửi đến lúc commit của 3 yêu cầu là *34 063 – 34 106 ms*. Gần như toàn bộ là thời gian Finance ngừng, trong đó có 25 giây cố ý chờ để chụp ảnh.

| Trước khôi phục (22:33:28) | Sau khôi phục (22:34:03) |
|---|---|
| ![Queue tuition.create: Ready 3, Consumers 0](../trinh-bay/anh/queue-truoc-khoi-phuc.png) | ![Queue tuition.create: Ready 0, Consumers 1](../trinh-bay/anh/queue-sau-khoi-phuc.png) |
| Ready 3, Unacked 0, **Consumers 0**. Ba thông điệp persistent đang chờ trong queue durable. | Ready 0, Unacked 0, **Consumers 1**. Ba thông điệp đã được xử lý hết. |

Đây chính là "độ trễ đổi lấy tính sẵn sàng" của phương án bất đồng bộ.

**Nhận xét:**
- Luồng REST thất bại (503), nhưng **không nhanh**: mất *4 006 ms*, dù `HTTP_TIMEOUT_SECONDS` chỉ là 3 giây. Academic phải tự quyết định gửi lại hay báo lỗi cho người dùng.
  - Nguyên nhân (đã đo ngày 05/12): khi container `finance-api` dừng, DNS nội bộ của Docker không còn tên `finance-api`. Lệnh tra tên từ trong container `academic` mất *4 006 ms* mới báo lỗi `No address associated with hostname`; gọi bằng httpx thì `ConnectError` sau *4 038 ms*. Bước tra tên này nằm ngoài timeout của httpx. Thời gian này không cố định: lượt `demo/run.py` của nhóm (`chu-de-06/evidence/493ce8a337`) đo được *8 009 ms* cho cùng tình huống. Vì vậy kết luận đúng là "503 sau 4–8 giây, lâu hơn timeout 3 s".
  - Ý nghĩa: với đồng bộ, Finance ngừng không chỉ làm yêu cầu thất bại mà còn có thể **giữ người gọi chờ lâu hơn timeout đã đặt**. Luồng async không bị ảnh hưởng vì Academic chỉ nói chuyện với RabbitMQ.
- Luồng async không mất yêu cầu nào. Người gọi nhận 202 ngay, Finance xử lý bù khi chạy lại, không ai phải gửi lại.
- Dữ liệu hai bên chỉ khớp *sau khi* Finance phục hồi. Trong lúc gián đoạn, Academic đã "nhận" yêu cầu nhưng Finance chưa có khoản thu. Đó là nhất quán cuối cùng.

## 2.3. Ca 6: xử lý lặp

Script: `tv3/scripts/ca6_xu_ly_lap.py --mo-phong-sap --timeout-rest`. Bằng chứng: `tv3/bang-chung/06-ca6-xu-ly-lap/20261205-225037/`. Kết quả **16/16 tiêu chí đạt**.

| Phần | Tình huống lặp | Kết quả quan sát | Số dòng |
|---|---|---|---|
| A | Academic gửi 2 lần cùng payload qua RabbitMQ | 202, 202. Worker: `created` rồi `duplicate` | 1 |
| B | REST cùng ID, số tiền khác | **409**, số tiền cũ giữ nguyên | 1 |
| C | REST cùng ID, cùng nội dung | 200 `duplicate`, trả lại khoản thu cũ | 1 |
| D | RabbitMQ cùng ID, nội dung khác | Academic vẫn trả **202**. Worker ghi `conflict` rồi `rejected` (`basic_reject`, không đưa lại queue), không sửa dữ liệu | 1 |
| E | Worker chết **sau COMMIT, trước ACK** | Xem bên dưới | 1 |
| F | REST **timeout** (504) nhưng Finance vẫn ghi, Academic gửi lại | Lần 1: 504 sau *3 008 ms*. Finance commit ở *+5 021 ms*. Gửi lại: 200 `duplicate` | 1 |

**Cách chèn độ trễ mà không sửa mã chung.** Phần E và F cần một khoảng hở có chủ đích. TV3 không sửa `chu-de-06/app/`, mà dùng tệp `tv3/scripts/tv3-tre.override.yaml` để thay **lệnh khởi động** của container: container chạy `tv3/scripts/tre.py`, tệp này bọc hàm `database.record` của mã chung, ngủ `TV3_TRE_SAU_GHI` giây sau COMMIT (worker, phần E) hoặc `TV3_TRE_TRUOC_GHI` giây trước khi ghi (finance-api, phần F), rồi chạy đúng `app.worker.main()` hoặc `app.finance:app`. Xong mỗi phần, script tạo lại container bằng `compose.yaml` gốc.

**Phần E: thông điệp được giao lại thật sự.** Worker chờ 20 giây giữa COMMIT và ACK.
1. Worker COMMIT khoản thu lúc *22:49:56.966*. Queue lúc đó: Ready = 0, **Unacked = 1**.
2. Kill worker lúc *22:50:06.605*, trước khi kịp ack.
3. Queue lúc *22:50:16.690*: **Ready = 1**, Consumers = 0. RabbitMQ coi thông điệp chưa xử lý và đưa lại vào queue.
4. Tạo lại worker bằng lệnh gốc. Lúc *22:50:17.490* worker nhận lại thông điệp với `redelivered = true`. Log của Academic chỉ có **1** sự kiện `sent` cho ID này, nên đây là thông điệp cũ được broker giao lại, không phải Academic gửi mới.
5. Worker thấy `request_id` đã có, ghi `duplicate`, rồi ack. Kết quả vẫn **đúng 1 dòng**.

**Phần F: lặp ở luồng đồng bộ.** Timeout không có nghĩa là thất bại. Academic hết 3 giây chờ nên trả 504 ("Hết thời gian chờ Finance. Tra cứu theo request_id."), nhưng Finance vẫn chạy tiếp và commit. Nếu Academic coi 504 là "chưa tạo" rồi gửi lại với **ID mới**, sinh viên sẽ bị tính phí hai lần. Hệ thống tránh được vì Academic gửi lại với **cùng `request_id`**.

## 2.4. Hệ thống chống lặp ở đâu, còn hở ở đâu

| Nguồn gây lặp | Đã chặn bằng | Ghi chú |
|---|---|---|
| Worker chết giữa commit và ack (E) | Khóa chính + `ON CONFLICT DO NOTHING` | Đã chứng minh |
| Academic/người dùng bấm gửi 2 lần (A, C) | Cùng `request_id` cho ra `duplicate` | Yêu cầu: bên gửi phải tái sử dụng ID khi gửi lại |
| REST timeout rồi gửi lại (F) | Như trên | Đã chứng minh |
| Publisher không nhận được confirm rồi gửi lại | Như trên | Cùng cơ chế, chưa dựng riêng ca này |
| API và worker cùng nhận một ID một lúc | Khóa chính: lệnh INSERT thứ hai không chèn được | Không thể có 2 dòng |

**Giới hạn còn lại:**
1. **Xung đột qua queue không được báo về Academic** (phần D). Academic đã trả 202 trước khi worker phát hiện `conflict`; thông điệp bị reject và lỗi chỉ nằm trong log. Hệ thống thật cần thêm kênh phản hồi: một queue kết quả, một Dead-letter Queue, hoặc API cho Academic tra trạng thái.
2. **Gửi lại với ID mới thì không chặn được.** Idempotency chỉ có tác dụng khi bên gửi giữ nguyên `request_id`.
3. **Thông điệp hỏng hoặc xung đột bị bỏ** (`basic_reject(requeue=False)`) mà không có DLQ, nên chỉ còn dấu vết trong log.
4. **`processed_at` chỉ có trong log**, không lưu trong bảng. Khi container bị tạo lại, log cũ mất theo, nên script TV3 phải đọc log trước khi tạo lại.
5. Số liệu của Management API cập nhật theo chu kỳ khoảng 5 giây, vì vậy ảnh chụp queue có thể trễ vài giây so với thực tế.

## 2.5. Đối chiếu với tiêu chí đánh giá

| Tiêu chí (trọng số) | Phần TV3 đóng góp |
|---|---|
| Lý thuyết, so sánh giải pháp (20%) | Mục 2.1: nhất quán mạnh và cuối cùng, at-least-once, ack sau commit, idempotency |
| Phân tích, kiến trúc, luồng dữ liệu (15%) | `01-phan-tich-finance.md`: bảng dữ liệu của mã chung, quy tắc trùng ID, sơ đồ điểm confirm và điểm ack |
| Demo đúng cơ chế (35%) | Ca 4 (3 yêu cầu sống sót khi Finance ngừng), ca 6E (giao lại thật sự, vẫn 1 dòng) |
| Kiểm thử, minh chứng, chạy lại được (15%) | 4 script, mỗi lần chạy lưu `results.json` và log. `bang-doi-chieu-id.md` sinh tự động |
| Thuyết trình, vấn đáp (15%) | `tv3/trinh-bay/`: kịch bản 3 phút, 15 câu vấn đáp |

Bảng đối chiếu ID đầy đủ nằm ở `tv3/bao-cao/bang-doi-chieu-id.md`.
