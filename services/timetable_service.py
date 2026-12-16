"""Chương trình THỜI KHÓA BIỂU (Subscriber): thêm môn và in danh sách môn."""

from contextlib import closing

from common import base_parser, log, open_db, run_subscriber

TAG = "THỜI KHÓA BIỂU"


def main():
    parser = base_parser("Dịch vụ Thời khóa biểu")
    parser.add_argument("--shared", action="store_true", help="đọc queue dùng chung (câu 2)")
    args = parser.parse_args()

    with closing(open_db(args.lab, "timetable")) as db:
        # Khóa chính (sinh viên, môn): nhận trùng cũng không thêm môn lần hai
        db.execute("""CREATE TABLE IF NOT EXISTS timetable (
                        student_id TEXT, course_id TEXT, PRIMARY KEY (student_id, course_id))""")

        def handle(event):
            student = event["student_id"]
            with db:
                db.execute("INSERT OR IGNORE INTO timetable VALUES (?, ?)",
                           (student, event["course_id"]))
            rows = db.execute("SELECT course_id FROM timetable WHERE student_id = ? ORDER BY rowid",
                              (student,))
            courses = ", ".join(row[0] for row in rows)
            log(TAG, f"Thêm môn {event['course_id']} | Danh sách môn của {student}: {courses}")

        run_subscriber(TAG, "timetable", args.lab, handle, args.shared)


if __name__ == "__main__":
    main()
