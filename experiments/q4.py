"""Câu 4: thêm subscriber Thống kê mà không sửa Đăng ký."""

import hashlib

from experiments.runner import ROOT, Lab, check


def fingerprint():
    return hashlib.sha256((ROOT / "registration.py").read_bytes()).hexdigest()


with Lab("auto-q4", "CÂU 4: Thêm subscriber Thống kê sĩ số") as lab:
    before = fingerprint()
    print(f"SHA-256 registration.py TRƯỚC: {before}")

    email = lab.start("email")
    lab.registration("register", "SV001", "INT101:3")
    email.wait_for("Đã gửi email")

    print("\n--- Cắm thêm Thống kê khi hệ thống đang chạy ---")
    statistics = lab.start("statistics")
    lab.registration("register", "SV004", "INT101:3")
    lab.registration("register", "SV005", "INT101:3")
    statistics.wait_for("Sĩ số môn INT101: 2 sinh viên")

    after = fingerprint()
    print(f"SHA-256 registration.py SAU:   {after}")
    check(before == after, "registration.py không thay đổi")
    check(statistics.count("Nhận event_id=") == 2,
          "Thống kê chỉ nhận 2 message gửi SAU khi nó bind queue (không nhận của SV001)")
