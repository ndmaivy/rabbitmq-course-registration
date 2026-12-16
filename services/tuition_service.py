"""Chương trình HỌC PHÍ (Subscriber): cộng dồn số tín chỉ x 500.000 VNĐ."""

from contextlib import closing

from common import base_parser, log, open_db, run_subscriber

TAG = "HỌC PHÍ"
PRICE_PER_CREDIT = 500_000


def create_tables(db):
    db.execute("CREATE TABLE IF NOT EXISTS tuition (student_id TEXT PRIMARY KEY, total INTEGER NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS processed_events (event_id TEXT PRIMARY KEY)")


def add_tuition(db, event, idempotent=True):
    """Cộng học phí. Trả về (đã_cộng, tổng_hiện_tại).

    idempotent=False chỉ để minh họa lỗi cộng trùng ở câu 5.
    """
    student = event["student_id"]
    amount = event["credits"] * PRICE_PER_CREDIT
    applied = True

    # "with db" = MỘT transaction: ghi event_id và cộng tiền cùng thành công
    # hoặc cùng bị hủy (rollback) nếu có lỗi ở giữa.
    with db:
        if idempotent:
            # PRIMARY KEY chặn event_id đã xử lý; rowcount = 0 nghĩa là bị trùng
            inserted = db.execute("INSERT OR IGNORE INTO processed_events VALUES (?)",
                                  (event["event_id"],))
            applied = inserted.rowcount == 1
        if applied:
            db.execute("""INSERT INTO tuition (student_id, total) VALUES (?, ?)
                          ON CONFLICT(student_id) DO UPDATE SET total = total + excluded.total""",
                       (student, amount))

    total, = db.execute("SELECT total FROM tuition WHERE student_id = ?", (student,)).fetchone() or (0,)
    return applied, total


def main():
    parser = base_parser("Dịch vụ Học phí")
    parser.add_argument("--shared", action="store_true", help="đọc queue dùng chung (câu 2)")
    parser.add_argument("--no-idempotency", action="store_true",
                        help="TẮT chống trùng, chỉ để minh họa lỗi ở câu 5")
    args = parser.parse_args()

    with closing(open_db(args.lab, "tuition")) as db:
        create_tables(db)

        def handle(event):
            applied, total = add_tuition(db, event, idempotent=not args.no_idempotency)
            student = event["student_id"]
            if applied:
                amount = event["credits"] * PRICE_PER_CREDIT
                log(TAG, f"Cộng {event['credits']} tín chỉ x {PRICE_PER_CREDIT:,} = {amount:,} VNĐ "
                         f"(môn {event['course_id']})")
            else:
                log(TAG, "TRÙNG event_id -> bỏ qua, KHÔNG cộng tiền")
            log(TAG, f"Tổng học phí của {student}: {total:,} VNĐ")

        mode = "TẮT (sẽ bị cộng trùng)" if args.no_idempotency else "BẬT"
        log(TAG, f"Chống xử lý trùng (idempotency): {mode}")
        run_subscriber(TAG, "tuition", args.lab, handle, args.shared)


if __name__ == "__main__":
    main()
