"""Câu 5: gửi lại cùng event_id, trước và sau khi chống trùng."""

from experiments.runner import Lab, check

with Lab("auto-q5-loi", "CÂU 5A: CHƯA chống trùng") as lab:
    tuition = lab.start("tuition", "--no-idempotency")
    [event_id] = lab.registration("register", "SV006", "INT101:3")
    tuition.wait_for("Tổng học phí")
    [resent] = lab.registration("resend")
    tuition.wait_for("Tổng học phí", 2)
    check(resent == event_id, "Gửi lại đúng event_id cũ")
    check(tuition.lines[-1].endswith("3,000,000 VNĐ"), "LỖI tái hiện: học phí bị cộng 2 lần (3,000,000)")

with Lab("auto-q5-sua", "CÂU 5B: ĐÃ chống trùng bằng SQLite") as lab:
    tuition = lab.start("tuition")
    [event_id] = lab.registration("register", "SV006", "INT101:3")
    tuition.wait_for("Tổng học phí")
    lab.registration("resend", event_id)
    tuition.wait_for("Tổng học phí", 2)
    check(tuition.count("TRÙNG event_id") == 1, "Phát hiện thông báo trùng")
    check(tuition.lines[-1].endswith("1,500,000 VNĐ"), "Học phí vẫn là 1,500,000")

    print("\n--- Tắt Học phí, bật lại rồi gửi trùng lần nữa (trạng thái nằm trong SQLite) ---")
    tuition.stop()
    tuition = lab.start("tuition")
    lab.registration("resend", event_id)
    tuition.wait_for("Tổng học phí")
    check(tuition.count("TRÙNG event_id") == 1 and tuition.lines[-1].endswith("1,500,000 VNĐ"),
          "Sau khi khởi động lại vẫn không cộng trùng")
