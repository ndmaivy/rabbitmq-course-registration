"""Câu 3: tắt Học phí, đăng ký 5 môn, bật lại."""

from experiments.runner import Lab, check, wait_until

with Lab("auto-q3", "CÂU 3: Học phí offline, message chờ trong queue") as lab:
    print("\n--- Bước 1: bật Học phí để tạo queue, rồi TẮT ---")
    tuition = lab.start("tuition")
    tuition.stop()
    wait_until(lambda: lab.queue_state("tuition")[1] == 0, "Học phí ngắt kết nối")
    check(True, "Học phí đã tắt (0 consumer)")

    print("\n--- Bước 2: đăng ký 5 môn khi Học phí đang tắt ---")
    events = lab.registration("register", "SV003",
                              "INT101:3", "INT102:3", "INT103:2", "INT104:3", "INT105:2")
    waiting, consumers = lab.queue_state("tuition")
    print(f"Queue Học phí: {waiting} message đang chờ, {consumers} consumer")
    check(waiting == 5 and consumers == 0, "5 message được giữ lại trong queue")

    print("\n--- Bước 3: bật lại Học phí ---")
    tuition = lab.start("tuition")
    tuition.wait_for("6,500,000 VNĐ")
    check(all(tuition.count(f"Nhận event_id={e}") == 1 for e in events), "Nhận đủ 5/5 thông báo")
    wait_until(lambda: lab.queue_state("tuition")[0] == 0, "queue rỗng")
    check(True, "Tổng 13 tín chỉ = 6,500,000 VNĐ, queue còn 0 message")
