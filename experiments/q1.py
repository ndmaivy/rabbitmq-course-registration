"""Câu 1: đăng ký một môn, cả 3 subscriber đều nhận."""

from experiments.runner import Lab, check

with Lab("auto-q1", "CÂU 1: Một thông báo -> Email, Học phí, Thời khóa biểu") as lab:
    services = [lab.start(name) for name in ("email", "tuition", "timetable")]
    [event_id] = lab.registration("register", "SV001", "INT101:3")

    for service in services:
        service.wait_for(f"event_id={event_id}")
    services[0].wait_for("Đã gửi email")
    services[1].wait_for("1,500,000 VNĐ", 2)
    services[2].wait_for("INT101")
    check(True, f"Cả 3 subscriber đều nhận cùng event_id={event_id}")
