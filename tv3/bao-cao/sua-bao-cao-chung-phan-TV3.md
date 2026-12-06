# Hướng dẫn sửa báo cáo chung – phần TV3

Báo cáo chung: Google Docs "Bao_cao_Chu_de_06_Ban_nhap" (bản PDF 25 trang).
Bản xem trước (chỉ phần TV3): `tv3/bao-cao/Bao_cao_chung_chi_phan_TV3.pdf`, có các nhãn S3, S5–S8, S10–S13, S15 ở lề trái.

**Cách dùng:** đi lần lượt từ S1 đến S15 theo thứ tự trang. Mỗi mục có ba phần: **Tìm** (đoạn đang có trong báo cáo, dùng Ctrl+F trong Google Docs), **Thay bằng** (chép nguyên văn) và **Vì sao** (để trả lời khi bị hỏi). Trang ghi theo bản PDF 25 trang.

**Nguồn số liệu.** Không có số nào ước lượng.
- Lượt chạy chính thức của nhóm: `chu-de-06/evidence/493ce8a337` (`python demo/run.py`, 05/12/2026, đạt 6/6).
- Bằng chứng TV3 ngày 05/12, thư mục `tv3/bang-chung/`:

  | Thư mục | Nội dung | Tiêu chí đạt |
  |---|---|---|
  | `02-trien-khai/20261205-223300` | Triển khai, API tra cứu | 6/6 |
  | `04-doi-chieu-ca1-ca2/20261205-223301` | Đối chiếu Ca 1, Ca 2 | 4/4 |
  | `05-ca4-khoi-phuc/20261205-223403` | Ca 4, có ảnh queue | 9/9 |
  | `06-ca6-xu-ly-lap/20261205-225037` | Ca 6 và các tình huống lặp | 16/16 |
  | `07-kiem-tra-cheo-ca1/20261205-225536` | Kiểm tra chéo Ca 1 | 8/8 |

- Giờ trong báo cáo là giờ Việt Nam. Log gốc ghi giờ UTC (chậm hơn 7 tiếng).

## Phần nào là của TV3?

Theo `tv3/yeu-cau/phan-cong.md` và checklist trong báo cáo, TV3 phụ trách: Finance và cơ sở dữ liệu, Ca 4, Ca 6, phần phục hồi và nhất quán dữ liệu, mục 9.2, kiểm tra chéo Ca 1. TV3 làm Bảng 9.1 cùng TV1.

| Nhóm | Mục | Cách làm |
|---|---|---|
| **TV3 tự sửa** | S3 (6.4 cơ sở dữ liệu), S5 (Ca 4), S6–S7 (Ca 6), S8 (chỉ hai ô Ca 4, Ca 6), S11 (9.2), S12 (mục mới 9.3), S13 (chỉ hai dòng "Mục 9.2" và "TV3 kiểm Ca 1"), S15 (Phụ lục C) | Sửa thẳng vào Google Docs |
| **TV3 + TV1** | S10 (Bảng 9.1) | TV3 điền hai dòng "Hành vi khi Finance dừng" và "Xử lý trùng lặp". Các dòng còn lại dùng số Ca 1, 2, 5: để TV1 điền |
| **Không phải phần TV3** | S1 (bìa, GVHD), S2 (5.2 REST, của TV1), S4 (6.5 đo thời gian, của TV1), S9 (mã lượt chạy, của TV1), S14 (Chương 10, chung) | **Không tự sửa.** Gửi cho TV1 dưới dạng góp ý, kèm lý do ở mục "Vì sao" |

Riêng dòng TV3 trên bìa (họ tên, MSSV): bạn tự điền.

---

## Kết quả rà soát (đối chiếu với mã nguồn chung và yêu cầu của TV3)

**Đã đúng, giữ nguyên:**
- Các số đã điền: Ca 3 503 sau 8 009 ms; Ca 4 1 984–1 998 ms; Ca 6 15 ms và 8 ms. Mình đã tính lại từng số từ `events.log`.
- Mô tả khóa chính, `ON CONFLICT DO NOTHING`, 200/409, ack sau commit, reject `requeue=False`, worker chờ 2 giây khi lỗi SQLite. Tất cả khớp `app/database.py`, `app/worker.py`.

**Sai lệch với mã nguồn, cần sửa:**
1. **6.4:** báo cáo ghi `created_at` là "thời điểm ghi xong". Thực tế đó là lúc chạy INSERT, trước COMMIT. Ở Ca 1, `created_at` là .797, còn `processed_at` (sau commit) là .801. → **S3**
2. **6.5:** báo cáo ghi `response_at` "chỉ có ở luồng đồng bộ". Sai: hàm `reply()` trong `app/academic.py` ghi `response_at` cho cả hai luồng. Ca 2 có `response_at` = `confirmed_at`. → **S4** (phần của TV1, nhờ TV1 xác nhận)
3. **5.2 và 9.1:** báo cáo viết "lỗi ngay" và "chờ tối đa 3 giây". Thực tế 503 đến sau 4–8 giây vì Academic tra tên `finance-api` mất vài giây, mà bước tra tên nằm ngoài timeout 3 giây. → **S2, S10**
4. **9.1:** báo cáo viết "yêu cầu mất" cho cả 503 và 504. Không đúng với 504: TV3 đã đo được Finance vẫn ghi xong sau khi Academic báo 504. → **S10**
5. **9.2:** báo cáo xếp "lỗi tạm thời của SQLite" vào nhóm xử lý lặp. Không phải: lỗi xảy ra trước COMMIT nên lần đầu chưa ghi được gì, lần sau là `created` chứ không phải `duplicate`. Ngoài ra Ca 6 của `demo/run.py` thử nguồn "bên gửi gửi lại" (`redelivered = false`), không thử "broker giao lại". → **S11**
6. **Chương 10:** báo cáo viết "mọi yêu cầu đều mất khi Finance dừng". Chính xác hơn: yêu cầu bị từ chối, không được ghi, bên gửi phải tự gửi lại. → **S14**

**Thiếu so với phân công của TV3 (`tv3/yeu-cau/phan-cong.md`):**
- Phần "phục hồi và nhất quán dữ liệu" (việc ngày 07/12) chưa có mục riêng. → thêm mục mới **9.3** (**S12**); mục Hạn chế cũ chuyển thành 9.4.
- Theo checklist, Bảng 9.1 do "TV1 + TV3" điền, nhưng cột số đo còn trống. → điền đủ (**S10**)
- Việc ngày 03/12 (ID chưa tạo trả 404) và 04/12 (đối chiếu Ca 1, Ca 2) chưa có trong báo cáo. → Phụ lục C (**S15**)

---

## S1. [KHÔNG phải phần TV3 – chỉ góp ý] Trang 1 – Bìa
**Tìm:** `Giảng viên hướng dẫn: [CẦN ĐIỀN]`
**Thay bằng:** `Giảng viên hướng dẫn: Nguyễn Huy Trung`
Dòng TV3: tự điền họ tên và MSSV của bạn.

## S2. [KHÔNG phải phần TV3 – chỉ góp ý] Trang 7–8 – Mục 5.2
**Tìm:** `nếu bên nhận dừng, bên gửi nhận lỗi ngay và yêu cầu coi như mất trừ khi bên gửi tự thử lại. Trong bài toán này, Academic gọi POST /charges của Finance và chờ tối đa 3 giây:`

**Thay bằng:**
> nếu bên nhận dừng, bên gửi nhận lỗi và yêu cầu không được ghi, trừ khi bên gửi tự thử lại. Trong bài toán này, Academic gọi POST /charges của Finance với timeout 3 giây:

**Thêm vào cuối đoạn 5.2:**
> Lưu ý từ số đo: khi Finance dừng, lỗi 503 không đến ngay mà sau 4–8 giây (8 009 ms ở lượt 493ce8a337), lâu hơn timeout 3 giây. Nguyên nhân là container finance-api đã dừng nên DNS nội bộ của Docker mất vài giây mới báo không còn tên này, mà bước tra tên nằm ngoài timeout của httpx. Như vậy ở phương án đồng bộ, Finance dừng không chỉ làm yêu cầu thất bại mà còn giữ bên gọi chờ lâu hơn mức đã đặt.

**Vì sao:** TV3 đã đo trực tiếp trong container academic: tra tên `finance-api` mất 4 006 ms rồi báo `No address associated with hostname`.

## S3. [TV3 tự sửa] Trang 12 – Mục 6.4, bảng cột, dòng `created_at`
**Tìm:** `NOT NULL — thời điểm ghi xong`
**Thay bằng:** `NOT NULL — lúc chạy lệnh INSERT (trước COMMIT)`

**Thêm một câu dưới bảng:**
> Bảng không có cột processed_at. Thời điểm ghi xong (sau COMMIT) chỉ có trong log JSON, ở sự kiện created hoặc duplicate.

**Vì sao:** `app/database.py` tính `created_at = now()` khi tạo câu INSERT, còn COMMIT xảy ra lúc ra khỏi khối `with db`. Ca 1 của lượt 493ce8a337: `created_at` = 22:27:30.797, `processed_at` = 22:27:30.801.

## S4. [KHÔNG phải phần TV3 – chỉ góp ý] Trang 13 – Mục 6.5, bảng mốc thời gian (nhờ TV1 xác nhận)
**Dòng `response_at`, cột Ý nghĩa, tìm:** `Thời điểm nhận phản hồi (REST) — chỉ có ở luồng đồng bộ`
**Thay bằng:** `Thời điểm Academic có kết quả để trả về. Có ở cả hai luồng: REST là lúc nhận phản hồi của Finance; RabbitMQ là ngay sau khi broker confirm`

**Dòng `processed_at`, cột Ý nghĩa, tìm:** `Thời điểm ghi xong sau commit`
**Thay bằng:** `Thời điểm ghi xong sau COMMIT; chỉ có trong log JSON (sự kiện created hoặc duplicate), không lưu trong bảng charges`

**Vì sao:** hàm `reply()` trong `app/academic.py` ghi `response_at` cho mọi phản hồi. Ca 2 (493ce8a337-A01) có `confirmed_at` = `response_at` = 22:27:30.851.

## S5. [TV3 tự sửa] Trang 18 – Mục 8.5 Ca 4

**1. Xóa hộp vàng** `[CẦN KIỂM CHỨNG THỰC TẾ] Chạy ca này trên máy Docker, ghi RUN, kết quả tra cứu đúng 3 ID…`

**2. Điền bảng "Kết quả thực tế":**

| Hạng mục | Kết quả thực tế |
|---|---|
| Mã lượt chạy (RUN) | 493ce8a337 |
| Request_id đã dùng | 493ce8a337-Q0, 493ce8a337-Q1, 493ce8a337-Q2 (gửi ở Ca 3, không gửi lại) |
| Mã HTTP / trạng thái | Tra cứu cả 3 ID: 200, source = amqp; log worker có created cho từng ID |
| Thời gian đến phản hồi (response_at − sent_at) | — (không áp dụng cho Ca 4) |
| Thời gian đến xử lý xong (processed_at − sent_at) | 1 984 – 1 998 ms (gồm thời gian chờ trong queue khi Finance còn dừng) |
| Trạng thái queue (Ready / Unacked / Consumers) | Trước khi bật lại: 3 / 0 / 0. Sau khi xử lý xong: 0 / 0 / 1 |

**3. Thêm nhận xét dưới bảng:**
> Nhận xét: ba yêu cầu gửi lúc Finance dừng không mất. Khi bật lại hai service Finance, worker lấy lần lượt từng thông điệp (prefetch = 1) và ghi đủ 3 khoản thu trong khoảng 8 ms (22:27:44.257 – .265). Không ai phải gửi lại. Ca 4 đạt.

**4. Ảnh 8.6:** chèn hai ảnh `tv3/trinh-bay/anh/queue-truoc-khoi-phuc.png` và `queue-sau-khoi-phuc.png`. Chú thích:
> Ảnh 8.6: queue tuition.create trên Management UI, trước khôi phục (Ready 3, Unacked 0, Consumers 0) và sau khôi phục (Ready 0, Unacked 0, Consumers 1). Ảnh chụp ở lượt chạy lại của TV3 (20261205-223403), cùng kịch bản Ca 3 → Ca 4; lượt này đạt 9/9 tiêu chí.

**Ảnh 8.7:** chụp `GET /charges/493ce8a337-Q0` trên Swagger Finance (cổng 8001). Ảnh này không cần chạy lại demo vì khoản thu vẫn còn trong volume. Nếu không chụp, xóa chỗ Ảnh 8.7.

## S6. [TV3 tự sửa] Trang 19 – Mục 8.7 Ca 6

**1. Xóa hộp vàng** `[CẦN KIỂM CHỨNG THỰC TẾ] Chạy ca này trên máy Docker, ghi RUN, số dòng log created và duplicate…`

**2. Điền bảng "Kết quả thực tế":**

| Hạng mục | Kết quả thực tế |
|---|---|
| Mã lượt chạy (RUN) | 493ce8a337 |
| Request_id đã dùng | 493ce8a337-D01 (gửi 2 lần, cùng nội dung) |
| Mã HTTP / trạng thái | 202 và 202 (confirmed_at 22:27:59.177 và 22:27:59.189); tra cứu 200, một bản ghi |
| Thời gian đến phản hồi (response_at − sent_at) | — (không áp dụng cho Ca 6) |
| Thời gian đến xử lý xong (processed_at − sent_at) | Lần 1: created sau 15 ms. Lần 2: duplicate sau 8 ms |
| Trạng thái queue (Ready / Unacked / Consumers) | 0 / 0 / 1 sau khi xử lý xong |

**3. Thêm nhận xét dưới bảng:**
> Nhận xét: log worker có đúng 1 created và 1 duplicate; bảng charges chỉ có một bản ghi cho 493ce8a337-D01 (request_id là khóa chính nên không thể có dòng thứ hai). Cả hai lần worker nhận đều có redelivered = false: đây là hai thông điệp do Academic gửi, không phải broker giao lại. Trường hợp broker giao lại thật sự được TV3 thử riêng ở Phụ lục C (phần E). Ca 6 đạt.

## S7. [TV3 tự sửa] Trang 20 – Mục 8.7, chỗ Ảnh 8.10
**Thay** `[Chèn Ảnh 8.10: …]` bằng ảnh chụp log, hoặc dán 4 dòng sau (font Consolas):
```
22:27:59.175  received   493ce8a337-D01  redelivered=false
22:27:59.181  created    493ce8a337-D01
22:27:59.187  received   493ce8a337-D01  redelivered=false
22:27:59.188  duplicate  493ce8a337-D01
```
**Chú thích:**
> Ảnh 8.10: log finance-worker của lượt 493ce8a337 (giờ Việt Nam; log gốc ghi UTC): 1 created + 1 duplicate cho cùng một request_id.

## S8. [TV3 tự sửa] Trang 20 – Mục 8.8, cột "Kết quả thực tế"
- Dòng Ca 4: `Đạt (493ce8a337): tra được cả 3 ID; queue 0 / 0 / 1`
- Dòng Ca 6: `Đạt (493ce8a337): 1 created + 1 duplicate, một bản ghi`

(Ca 1, 2, 3, 5 do TV1, TV2 điền. Lượt 493ce8a337 đạt cả 6 ca.)

## S9. [KHÔNG phải phần TV3 – chỉ góp ý] Trang 20 – hộp vàng dưới Bảng 8.8 (nhờ TV1 xác nhận)
**Thay bằng:**
> Bằng chứng chính thức: lượt 493ce8a337, chạy python demo/run.py ngày 05/12/2026 trên Docker Desktop, đạt cả 6 ca. Thư mục chu-de-06/evidence/493ce8a337 (results.json, events.log).

## S10. [TV3 + TV1, sửa phần của mình] Trang 21 – Bảng 9.1 (TV1 + TV3)

**Dòng "Hành vi khi Finance dừng", cột Đồng bộ (REST), tìm:** `Lỗi ngay: 503 hoặc 504; yêu cầu mất, muốn thử lại phải gửi lại với cùng ID`
**Thay bằng:** `Báo lỗi 503 sau 4–8 giây (lâu hơn timeout 3 s), không ghi gì; bên gửi phải tự gửi lại với cùng ID. Riêng 504 thì Finance có thể vẫn ghi: phải tra theo ID trước khi gửi lại`

**Cột "Số đo / bằng chứng", điền từ trên xuống.** Các số Ca 1, 2, 5 lấy từ cùng lượt 493ce8a337.

| Tiêu chí | Số đo / bằng chứng |
|---|---|
| Thời điểm biết kết quả | Ca 1: 201 sau 32 ms (đã commit). Ca 2: 202 sau 9 ms, khoản thu ghi xong sau 14 ms |
| Hành vi khi Finance dừng | Ca 3: REST 503 sau 8 009 ms; 3 × 202 (7–8 ms); Ready 3 / Unacked 0 / Consumers 0. Ca 4: cả 3 được ghi khi Finance chạy lại |
| Độ bền thông điệp | Ca 5: Ready = 1 trước và sau khi restart broker; worker ghi 493ce8a337-P01 khi chạy lại |
| Xác nhận xử lý | Ca 2: confirmed_at sau 9 ms. Phụ lục C, phần E: sau COMMIT queue vẫn Unacked = 1 cho tới khi worker ack |
| Xử lý trùng lặp | Ca 6: 1 created + 1 duplicate, một bản ghi. Phụ lục C: khác nội dung → 409; broker giao lại sau khi worker chết → vẫn một bản ghi |
| Độ trễ | Ca 1: 32 ms đến phản hồi, 30 ms đến commit. Ca 2: 14 ms đến commit. Ca 4 (chờ Finance): 1 984 – 1 998 ms |
| Độ phức tạp | — (định tính) |

## S11. [TV3 tự sửa] Trang 21–22 – Mục 9.2

**1. Thay đoạn đầu** (từ `Thông điệp có thể được xử lý lặp trong ba trường hợp` đến `nên nó chọn giao lại cho chắc chắn.`) bằng:

> Một yêu cầu có thể đến Finance nhiều lần từ hai nguồn khác nhau. Nguồn thứ nhất là broker giao lại: worker đã COMMIT nhưng chưa kịp ack thì bị dừng hoặc mất kết nối với broker. Broker chưa nhận được ack nên không biết worker đã xử lý xong hay chưa, và giao lại thông điệp cho chắc (log có redelivered = true). Đây không phải lỗi mà là hệ quả tất yếu của ngữ nghĩa at-least-once. Nguồn thứ hai là bên gửi gửi lại cùng request_id: người dùng bấm hai lần, hoặc Academic gửi lại sau khi nhận 504. Trường hợp này hai thông điệp là hai lần gửi riêng (redelivered = false).
>
> Cần tách riêng một trường hợp trông giống nhưng không phải xử lý lặp: SQLite báo lỗi tạm thời (ví dụ database is locked) trước khi COMMIT. Worker thoát vòng nhận, thông điệp chưa ack quay lại queue, sau 2 giây worker kết nối lại và nhận lại thông điệp với redelivered = true. Vì lần đầu chưa ghi được gì nên lần sau là created, không phải duplicate. Trường hợp này suy ra từ app/worker.py; nhóm chưa dựng ca thử riêng.

**2. Đoạn thứ hai** (`Vì vậy, chống trùng lặp không thể đặt ở tầng giao vận…`): giữ nguyên, chỉ thay câu cuối `Ca 6 kiểm chứng trực tiếp tính chất này: …` bằng:
> Ca 6 kiểm chứng nguồn thứ hai: gửi hai lần cùng ID và nội dung, hệ thống ghi đúng một bản ghi, log đúng một created cộng một duplicate. Nguồn thứ nhất được TV3 dựng thật ở Phụ lục C (phần E).

**3. Thay hộp vàng** `[CẦN KIỂM CHỨNG THỰC TẾ] Xác nhận lại từ lần chạy thực tế…` bằng:
> Kết quả thực nghiệm. Ở lượt 493ce8a337, Ca 6 đếm được đúng 1 created + 1 duplicate và chỉ có một bản ghi cho 493ce8a337-D01. Với nguồn broker giao lại, TV3 cho worker chờ 20 giây giữa COMMIT và ack rồi dừng hẳn worker: queue chuyển từ Unacked = 1 về Ready = 1, worker mới nhận lại thông điệp với redelivered = true và ghi duplicate. Log Academic chỉ có một lần gửi, vẫn chỉ một bản ghi. Kết luận "at-least-once + xử lý idempotent" vì vậy có bằng chứng thực nghiệm cho cả hai nguồn lặp.

## S12. [TV3 tự sửa] Trang 22 – THÊM mục mới "9.3. Phục hồi và nhất quán dữ liệu" (phần TV3 viết)
Đặt ngay trước "9.3. Hạn chế và rủi ro", rồi đổi tên mục đó thành **"9.4. Hạn chế và rủi ro"**.

> **9.3. Phục hồi và nhất quán dữ liệu**
>
> **Phục hồi.** Khi Finance dừng (Ca 3), phương án bất đồng bộ vẫn nhận yêu cầu: ba lần gửi đều trả 202 và ba thông điệp nằm chờ trong queue (Ready = 3, Consumers = 0). Khi bật lại Finance (Ca 4), worker ghi đủ ba khoản thu mà không ai phải gửi lại. Phương án đồng bộ thì không tự phục hồi được: lần gửi lúc Finance dừng nhận 503 và không có gì được ghi, bên gửi phải tự giữ yêu cầu và gửi lại.
>
> **Nhất quán.** Hai phương án cho hai mức nhất quán khác nhau.
>
> | | Đồng bộ (REST) | Bất đồng bộ (RabbitMQ) |
> |---|---|---|
> | Khi Academic trả lời | Finance đã COMMIT (Ca 1: commit sau 30 ms, phản hồi 201 sau 32 ms) | Broker mới nhận thông điệp; Finance có thể chưa ghi |
> | Mức nhất quán | Nhất quán mạnh: trả lời xong là dữ liệu đã có | Nhất quán cuối cùng: dữ liệu khớp sau một khoảng thời gian |
> | Khoảng chưa khớp đo được | Không có | Ca 2: 14 ms. Ca 4: khoảng 2 giây, bằng thời gian Finance còn dừng |
>
> Trong khoảng chưa khớp, Academic đã báo "đã nhận" (202) nhưng tra cứu ở Finance chưa thấy khoản thu. Vì vậy với phương án bất đồng bộ, giao diện phải hiển thị trạng thái "đang xử lý" chứ không phải "đã tạo".
>
> **Hai điểm cần lưu ý khi xử lý lỗi.**
> - 504 không có nghĩa là thất bại. TV3 làm Finance chậm 5 giây: Academic trả 504 sau 3 008 ms, nhưng Finance vẫn ghi xong ở giây thứ 5. Nếu bên gửi coi 504 là "chưa tạo" rồi gửi lại với ID mới, sinh viên bị tính phí hai lần. Gửi lại với cùng request_id thì nhận 200 duplicate, vẫn một khoản thu (Phụ lục C, phần F).
> - Xung đột qua queue không được báo về Academic. Khi gửi cùng ID nhưng khác nội dung qua RabbitMQ, Academic vẫn trả 202; worker phát hiện xung đột, ghi log conflict rồi bỏ thông điệp (không đưa lại queue), nên lỗi chỉ còn trong log (Phụ lục C, phần D). Hệ thống thật cần thêm dead-letter queue hoặc API tra trạng thái để bên gửi biết.

## S13. [TV3 tự sửa] Trang 24–25 – Checklist bàn giao
- "Bảng so sánh Chương 9 điền đủ số đo": `Đã xong (TV1 xác nhận)`
- "Mục 9.2 có số liệu Ca 6": `Đã xong (TV3)`
- "Kiểm tra chéo…": `TV3 kiểm Ca 1: xong, 8/8 (Phụ lục C). TV1, TV2: [CẦN KIỂM CHỨNG]`

## S14. [KHÔNG phải phần TV3 – chỉ góp ý] Trang 22 – Chương 10
**Tìm:** `nhược điểm của nó là mọi yêu cầu đều mất khi Finance dừng.`
**Thay bằng:**
> nhược điểm của nó là khi Finance dừng, mọi yêu cầu đều bị từ chối (503 sau 4–8 giây) và không được ghi; bên gửi phải tự lưu và gửi lại.

**Hộp vàng cuối Chương 10:** sau khi nhóm điền xong Chương 8, thay bằng:
> Các số đo trong báo cáo lấy từ lượt 493ce8a337 (đạt 6/6 ca) và bằng chứng bổ sung của TV3 ở Phụ lục C.

## S15. [TV3 tự sửa] Cuối báo cáo – THÊM "Phụ lục C. Kiểm thử bổ sung của TV3"
Đặt sau Phụ lục B, trước Tài liệu tham khảo. Thêm dòng "Phụ lục C. Kiểm thử bổ sung của TV3" vào Mục lục.

> **Phụ lục C. Kiểm thử bổ sung của TV3**
>
> Các script nằm trong tv3/scripts/, chỉ dùng thư viện chuẩn Python và không sửa mã nguồn chung. Mỗi lần chạy lưu results.json và log vào tv3/bang-chung/. ID tự tạo có tiền tố TV3-.
>
> **C.1. Triển khai và API tra cứu** (02-trien-khai/20261205-223300, 6/6). Academic và Finance mở được Swagger; queue tuition.create durable và có consumer; finance-api và finance-worker dùng chung volume finance_data; tra ID chưa tạo trả 404; tạo rồi tra lại trả 200 đúng khoản thu.
>
> **C.2. Đối chiếu Ca 1, Ca 2** (04-doi-chieu-ca1-ca2/20261205-223301, 4/4). Ca 1 trả 201, Ca 2 trả 202; cả hai ID tra được trong Finance, khớp sinh viên, học kỳ và số tiền.
>
> **C.3. Kiểm tra chéo Ca 1** (07-kiem-tra-cheo-ca1/20261205-225536, 8/8). 493ce8a337-S01 trả 201 sau 32 ms, Finance ghi xong sau 30 ms, tra cứu khớp đủ 3 trường, source = rest, ID không dùng lại. Bằng chứng nhóm chưa có ca số tiền âm (YC01), TV3 thử bổ sung: amount_vnd âm thì nhận 422, tra lại 404, không tạo khoản thu.
>
> **C.4. Các tình huống lặp ngoài Ca 6** (06-ca6-xu-ly-lap/20261205-225037, 16/16). Mỗi tình huống đều chỉ có một khoản thu.
>
> | Phần | Tình huống | Kết quả quan sát |
> |---|---|---|
> | B | REST cùng ID, số tiền khác | 409 "request_id đã được dùng với dữ liệu khác", số tiền cũ giữ nguyên |
> | C | REST cùng ID, cùng nội dung | 200 duplicate |
> | D | RabbitMQ cùng ID, nội dung khác | Academic vẫn trả 202; worker ghi conflict rồi rejected (không đưa lại queue), dữ liệu không đổi |
> | E | Worker dừng sau COMMIT, trước ack | COMMIT lúc 22:49:56.966 (Unacked = 1); dừng worker lúc 22:50:06.605; queue về Ready = 1; worker mới nhận lại với redelivered = true lúc 22:50:17.490 → duplicate. Log Academic chỉ có một lần gửi |
> | F | REST hết giờ chờ rồi gửi lại cùng ID | 504 sau 3 008 ms, nhưng Finance vẫn ghi xong ở +5 021 ms; gửi lại nhận 200 duplicate |
>
> Phần E và F cần một khoảng chờ có chủ đích: E chờ giữa COMMIT và ack, F làm Finance chậm. TV3 tạo khoảng chờ bằng tệp override của Docker Compose, chỉ thay lệnh khởi động container, không sửa mã nguồn chung. Xong mỗi phần, container được tạo lại bằng compose.yaml gốc.
>
> **C.5. Thời gian chờ khi Finance dừng.** Ca 3 của lượt 493ce8a337: REST trả 503 sau 8 009 ms. Lượt chạy lại của TV3 (05-ca4-khoi-phuc/20261205-223403): 4 006 ms. Cả hai đều lâu hơn timeout 3 giây. TV3 đo trong container academic: tra tên finance-api mất 4 006 ms rồi báo "No address associated with hostname". Bước tra tên này nằm ngoài timeout của httpx.

---

## Câu hỏi có thể gặp khi bảo vệ (TV3)

- **Vì sao Ca 6 có redelivered = false mà vẫn gọi là xử lý lặp?** Đó là lặp do bên gửi gửi hai lần. Lặp do broker giao lại có redelivered = true, xem Phụ lục C, phần E. Cả hai đều đi qua cùng một hàm `record()` nên đều ra duplicate.
- **Vì sao không ack trước khi ghi cho khỏi lặp?** Nếu worker chết sau ack mà trước khi ghi, thông điệp mất hẳn. Lặp thì chặn được bằng khóa chính, còn mất thì không lấy lại được.
- **503 sao lại lâu hơn timeout 3 giây?** Bước tra tên `finance-api` nằm ngoài timeout của httpx. Khi container dừng, DNS của Docker mất 4–8 giây mới báo lỗi.
- **created_at và processed_at khác nhau thế nào?** created_at lưu trong bảng, lấy lúc chạy INSERT (trước COMMIT). processed_at chỉ có trong log, lấy sau COMMIT.
