"""Câu 2: cả 3 subscriber đọc chung một queue."""

import time

from experiments.runner import Lab, check, wait_until

with Lab("auto-q2", "CÂU 2: 3 subscriber cùng đọc MỘT queue") as lab:
    services = [lab.start(name, "--shared") for name in ("email", "tuition", "timetable")]
    check(lab.queue_state("shared")[1] == 3, "Queue dùng chung đang có 3 consumer")

    courses = ["INT101:3", "INT102:3", "INT103:2", "INT104:3", "INT105:2", "INT106:4"]
    events = lab.registration("register", "SV002", *courses)

    def deliveries():
        return sum(service.count("Nhận event_id=") for service in services)

    wait_until(lambda: deliveries() >= len(events), "đủ 6 lượt nhận")
    time.sleep(1)  # đợi thêm để chắc chắn không có lượt nhận thừa

    counts = [service.count("Nhận event_id=") for service in services]
    print(f"\nSố message mỗi chương trình nhận: Email={counts[0]}, "
          f"Học phí={counts[1]}, Thời khóa biểu={counts[2]}")
    for event_id in events:
        receivers = sum(service.count(f"Nhận event_id={event_id}") for service in services)
        check(receivers == 1, f"event_id={event_id} chỉ đến đúng 1 consumer")
    check(sum(counts) == 6 and min(counts) > 0, "6 message được CHIA cho 3 consumer, không nhân bản")
