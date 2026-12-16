# Thông báo đăng ký môn học với RabbitMQ

Khi sinh viên đăng ký một môn học, chương trình Đăng ký phát một thông báo để các chương trình Email, Học phí và Thời khóa biểu xử lý độc lập theo mẫu Publisher–Subscriber.

## Cách hệ thống hoạt động

Chương trình [Đăng ký](registration.py) gửi thông báo đến một Fanout Exchange của RabbitMQ. Exchange sao chép thông báo vào mọi hàng đợi đã liên kết với nó, nên chương trình Đăng ký không cần biết có những chương trình nào nhận.

Mỗi thông báo gồm 4 trường: `event_id`, `student_id`, `course_id` và `credits`.

| Chương trình | Hàng đợi | Kết quả khi SV001 đăng ký INT101, 3 tín chỉ |
| --- | --- | --- |
| [Email](services/email_service.py) | `main.email` | In xác nhận đã gửi email cho SV001 |
| [Học phí](services/tuition_service.py) | `main.tuition` | Tính 3 × 500.000 = 1.500.000 đồng |
| [Thời khóa biểu](services/timetable_service.py) | `main.timetable` | Thêm INT101 vào danh sách môn của SV001 |


## Kết quả thực nghiệm

### Câu 1. Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

**Có.** Khi SV001 đăng ký môn INT101 gồm 3 tín chỉ, cả ba chương trình đều nhận được cùng một `event_id`. Mỗi chương trình có một hàng đợi riêng nên đều nhận được một bản sao thông báo từ Fanout Exchange. Email in xác nhận, Học phí tính 1.500.000 đồng và Thời khóa biểu thêm môn INT101.

![Kết quả câu 1](evidence/q1.png)

### Câu 2. Nếu cả 3 chương trình cùng đọc một hàng đợi thì chuyện gì xảy ra? Vì sao?

**Ba chương trình chia nhau xử lý các thông báo.** Khi đăng ký 6 môn từ INT101 đến INT106, mỗi chương trình nhận 2 thông báo, mỗi `event_id` chỉ xuất hiện ở một consumer. RabbitMQ phân chia các thông báo trong cùng một hàng đợi thay vì sao chép cho tất cả nên mỗi chương trình có thể bỏ sót những môn mà chương trình khác đã xử lý.

![Kết quả câu 2](evidence/q2.png)

### Câu 3. Tắt Học phí, đăng ký 5 môn rồi bật lại: Học phí có nhận đủ 5 không? Nếu mất thì sửa thế nào?

**Có, Học phí nhận đủ cả 5 thông báo.** Khi tắt chương trình Học phí và đăng ký 5 môn cho SV003, RabbitMQ vẫn giữ 5 thông báo trong hàng đợi. Sau khi bật lại, Học phí xử lý đủ 5 thông báo với tổng 13 tín chỉ, tương ứng 6.500.000 đồng. Nguyên nhân là do hàng đợi đã được tạo và liên kết với exchange trước khi gửi thông báo. Để tránh mất thông báo khi RabbitMQ khởi động lại, cần sử dụng durable queue, persistent message và chỉ ACK sau khi xử lý thành công.

![Kết quả câu 3](evidence/q3.png)

### Câu 4. Muốn thêm chương trình Thống kê sĩ số từng môn, có phải sửa chương trình Đăng ký không?

**Không cần sửa chương trình Đăng ký.** Chỉ cần tạo chương trình Thống kê với một hàng đợi riêng và liên kết với exchange hiện có. Khi SV004 và SV005 đăng ký môn INT101, chương trình Thống kê nhận được thông báo và cập nhật sĩ số từ 1 lên 2. Sau khi thêm chương trình Thống kê, chương trình Đăng ký vẫn hoạt động bình thường mà không cần sửa code. Tuy nhiên, Thống kê chỉ nhận được các thông báo mới kể từ khi hàng đợi của nó được liên kết với exchange, không nhận được những thông báo đã gửi trước đó.

![Kết quả câu 4](evidence/q4.png)

### Câu 5. Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không? Sửa thế nào?

**Có, nếu chưa có cơ chế chống xử lý trùng.** Khi gửi lại thông báo đăng ký môn INT101 của SV006 với cùng `event_id`, học phí bị cộng từ 1.500.000 lên 3.000.000 đồng. Để sửa có thể sử dụng SQLite lưu các `event_id` đã xử lý, đồng thời thực hiện việc lưu mã thông báo và cập nhật học phí trong cùng một transaction. Nếu nhận lại thông báo có mã đã tồn tại thì bỏ qua, không cộng thêm tiền. Sau khi áp dụng cơ chế này, học phí vẫn giữ nguyên 1.500.000 đồng kể cả khi tắt và khởi động lại chương trình Học phí.

![Kết quả câu 5](evidence/q5.png)

## Chạy thử

Cần Python 3 và Docker Desktop đang chạy. Đã kiểm thử trên macOS với Python 3.12.7, Pika 1.5.2, RabbitMQ 4.4.2 và Docker 29.2.0.

Mở Terminal tại thư mục gốc của repository, tạo môi trường ảo, cài thư viện và khởi động RabbitMQ:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
docker compose up -d --wait
```

RabbitMQ Management: <http://localhost:15672> (tài khoản `guest`, mật khẩu `guest`).

Chạy cả 5 câu:

```bash
python -m experiments.run_all
```

Chạy riêng từng câu:

```bash
python -m experiments.q1
python -m experiments.q2
python -m experiments.q3
python -m experiments.q4
python -m experiments.q5
```

Dừng RabbitMQ:

```bash
docker compose down
```

## Chạy từng chương trình

Khởi động RabbitMQ như trên. Mở ba cửa sổ Terminal tại thư mục gốc, chạy `source .venv/bin/activate` trong mỗi cửa sổ, sau đó mỗi cửa sổ chạy một Subscriber:

```bash
python -m services.email_service
```

```bash
python -m services.tuition_service
```

```bash
python -m services.timetable_service
```

Chương trình Thống kê chạy ở một cửa sổ khác:

```bash
python -m services.statistics_service
```

Khi các Subscriber đã sẵn sàng, mở thêm một cửa sổ, kích hoạt môi trường ảo và đăng ký môn học:

```bash
python registration.py register SV001 INT101:3
```

Gửi lại thông báo gần nhất với cùng `event_id`:

```bash
python registration.py resend
```

Để gửi lại một thông báo cụ thể, thêm `event_id` của thông báo đó sau `resend`.

Nhấn `Control + C` để tắt một Subscriber. Một số tùy chọn khác:

- `--shared`: thêm vào lệnh Email, Học phí, Thời khóa biểu để đọc chung một hàng đợi (câu 2).
- `--no-idempotency`: thêm vào lệnh Học phí để tắt chống xử lý trùng (câu 5).
- `--lab <tên>`: tách riêng exchange, hàng đợi và dữ liệu. Mặc định là `main`. Phải dùng cùng một tên cho Đăng ký và các Subscriber, với Đăng ký thì đặt trước `register` hoặc `resend`.
- `python reset.py --lab main`: xóa hàng đợi và dữ liệu của lab để chạy lại từ đầu.
