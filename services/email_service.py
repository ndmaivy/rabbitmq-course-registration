"""Chương trình EMAIL (Subscriber): mô phỏng gửi email xác nhận."""

from common import base_parser, log, run_subscriber

TAG = "EMAIL"


def handle(event):
    log(TAG, f"Đã gửi email xác nhận cho sinh viên {event['student_id']} "
             f"(môn {event['course_id']}, {event['credits']} tín chỉ)")


def main():
    parser = base_parser("Dịch vụ Email")
    parser.add_argument("--shared", action="store_true", help="đọc queue dùng chung (câu 2)")
    args = parser.parse_args()
    run_subscriber(TAG, "email", args.lab, handle, args.shared)


if __name__ == "__main__":
    main()
