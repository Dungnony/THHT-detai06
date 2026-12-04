# Phân công nhóm từ 02 đến 08/12/2026

## Việc của TV3 (người dùng)
| Ngày | Loại việc | Việc cần thực hiện | Sản phẩm và tiêu chí nghiệm thu | Yêu cầu |
|---|---|---|---|---|
| 02/12 | Chuẩn bị | Đọc finance.py, database.py và xác định khóa chính. | Mô tả cách tra khoản thu và quy tắc trùng ID. | YC02, YC07 |
| 03/12 | Triển khai | Kiểm tra volume SQLite dùng chung và API Finance. | API tra cứu hoạt động, ID chưa tạo trả 404. | YC02, YC09 |
| 04/12 | Đối chiếu | Tra hai ID ở ca 1 và 2, kiểm tra số tiền và học kỳ. | Hai bản ghi khớp với payload của TV1 và TV2. | YC01, YC02 |
| 05/12 | Kiểm thử | Ca 4: bật lại Finance và tra đúng ba ID TV1 bàn giao. | Ba khoản thu và ảnh queue đã xử lý hết. | YC05 |
| 06/12 | Kiểm thử | Ca 6: gửi hai lần cùng ID và nội dung qua RabbitMQ. | Một dòng SQLite, hai log created và duplicate. | YC07 |
| 07/12 | Báo cáo | Viết phần phục hồi và nhất quán dữ liệu. Kiểm tra chéo ca 1. | Bảng đối chiếu ID, 1–2 slide và nhận xét cho TV1. | YC05, YC07 |
| 08/12 | Trình bày | Đối chiếu số liệu cuối, bật Finance và tra ba khoản thu. | Demo 3 phút, giải thích xử lý lặp và kết luận. | YC05, YC07, YC08 |

## Việc của TV1 và TV2 (để biết phụ thuộc)
| Ngày | TV | Việc | Sản phẩm |
|---|---|---|---|
| 02/12 | TV1 | Chốt hợp đồng hai API và mẫu payload. | Mẫu S-01 với bốn trường đúng schema. |
| 02/12 | TV2 | Đọc broker.py, worker.py, xác định đường đi của thông điệp. | Sơ đồ chỉ rõ điểm confirm và điểm ack. |
| 03/12 | TV1 | Dựng Compose, kiểm tra Academic Swagger, FINANCE_URL và timeout. | Mở được hai API gửi trên cổng 8000. |
| 03/12 | TV2 | Kiểm tra broker, volume, queue và worker trên Management UI. | Queue tuition.create có một consumer đang chờ. |
| 04/12 | TV1 | Ca 1: gửi REST với ID mới, tra khoản thu ở Finance. | Lưu phản hồi 201, payload và kết quả tra cùng ID. |
| 04/12 | TV2 | Ca 2: gửi async rồi ghép log theo ID. | Lưu 202, confirmed_at và log created của worker. |
| 05/12 | TV1 | Ca 3: dừng cả hai service Finance, gửi một REST và ba async. | **Bàn giao ba ID cho TV3**, lưu mã HTTP thực tế. |
| 05/12 | TV2 | Chụp trạng thái queue trước và sau khi gửi ba yêu cầu. | Ảnh Ready = 3, Consumers = 0 trước khi TV3 phục hồi. |
| 06/12 | TV1 | Chạy python demo/run.py sau khi các ca thủ công kết thúc. | Lưu thư mục evidence của một lượt chạy hoàn chỉnh. |
| 06/12 | TV2 | Ca 5: dừng worker, publish một ID, restart broker và bật worker. | Ảnh queue trước/sau restart, khoản thu khớp ID. |
| 07/12 | TV1 | Viết phần REST, timeout và hai khoảng thời gian. Kiểm tra chéo ca 5. | Bảng HTTP, số đo, 1–2 slide và nhận xét cho TV2. |
| 07/12 | TV2 | Viết phần lưu bền, confirm và manual ack. Kiểm tra chéo ca 6 (của TV3). | Sơ đồ, ảnh queue, 1–2 slide và nhận xét cho TV3. |
| 08/12 | TV1 | Ghép bảng so sánh và trình bày REST trước/sau gián đoạn. | Demo 2 phút, giải thích được mã phản hồi. |
| 08/12 | TV2 | Ghép sơ đồ, ảnh và trình bày ba thông điệp đang chờ. | Demo 2 phút, phân biệt confirm với ack. |
