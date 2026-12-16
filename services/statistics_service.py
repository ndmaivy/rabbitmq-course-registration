"""Chương trình THỐNG KÊ sĩ số (Subscriber thêm mới ở câu 4).

Chỉ cần tạo queue riêng và bind vào exchange; registration.py không đổi.
"""

from contextlib import closing

from common import base_parser, log, open_db, run_subscriber

TAG = "THỐNG KÊ"


def main():
    args = base_parser("Dịch vụ Thống kê sĩ số").parse_args()

    with closing(open_db(args.lab, "statistics")) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS enrollment (
                        course_id TEXT, student_id TEXT, PRIMARY KEY (course_id, student_id))""")

        def handle(event):
            course = event["course_id"]
            with db:
                db.execute("INSERT OR IGNORE INTO enrollment VALUES (?, ?)",
                           (course, event["student_id"]))
            count, = db.execute("SELECT COUNT(*) FROM enrollment WHERE course_id = ?",
                                (course,)).fetchone()
            log(TAG, f"Sĩ số môn {course}: {count} sinh viên")

        run_subscriber(TAG, "statistics", args.lab, handle)


if __name__ == "__main__":
    main()
