"""Chương trình ĐĂNG KÝ (Publisher).

Publisher chỉ biết exchange, KHÔNG biết có những subscriber nào.
"""

import json
import sys
import uuid
from contextlib import closing

import pika

from common import base_parser, connect, declare_exchange, log, open_db

TAG = "ĐĂNG KÝ"


def open_outbox(lab):
    """Lưu lại các thông báo đã tạo để có thể gửi lại đúng event_id cũ."""
    db = open_db(lab, "registration")
    db.execute("CREATE TABLE IF NOT EXISTS events (event_id TEXT PRIMARY KEY, body TEXT NOT NULL)")
    return db


def publish(channel, exchange, event, verb):
    channel.basic_publish(
        exchange=exchange,
        routing_key="",  # fanout bỏ qua routing key
        body=json.dumps(event),
        properties=pika.BasicProperties(
            content_type="application/json",
            delivery_mode=pika.DeliveryMode.Persistent,  # message được ghi xuống đĩa
        ),
        mandatory=True,  # báo lỗi nếu không có queue nào nhận
    )
    log(TAG, f"{verb} event_id={event['event_id']} | SV {event['student_id']} "
             f"| môn {event['course_id']} | {event['credits']} tín chỉ")


def parse_course(text):
    course, _, credits = text.partition(":")
    if not course or not credits.isdigit() or int(credits) == 0:
        sys.exit(f"Sai định dạng '{text}'. Ví dụ đúng: INT101:3")
    return course, int(credits)


def main():
    parser = base_parser("Đăng ký môn học và phát thông báo")
    commands = parser.add_subparsers(dest="command", required=True)
    register = commands.add_parser("register", help="đăng ký một hoặc nhiều môn")
    register.add_argument("student_id")
    register.add_argument("courses", nargs="+", metavar="MÃ_MÔN:TÍN_CHỈ")
    resend = commands.add_parser("resend", help="gửi lại thông báo cũ (giữ nguyên event_id)")
    resend.add_argument("event_id", nargs="?", help="bỏ trống = thông báo gần nhất")
    args = parser.parse_args()

    with closing(open_outbox(args.lab)) as db:
        if args.command == "register":
            events = [
                {"event_id": str(uuid.uuid4()), "student_id": args.student_id,
                 "course_id": course, "credits": credits}
                for course, credits in map(parse_course, args.courses)
            ]
            # Lưu TRƯỚC khi gửi: nếu gửi lỗi vẫn gửi lại được bằng resend
            with db:
                db.executemany("INSERT INTO events VALUES (?, ?)",
                               [(e["event_id"], json.dumps(e)) for e in events])
            verb = "Đã gửi"
        else:
            if args.event_id:
                row = db.execute("SELECT body FROM events WHERE event_id = ?",
                                 (args.event_id,)).fetchone()
            else:
                row = db.execute("SELECT body FROM events ORDER BY rowid DESC LIMIT 1").fetchone()
            if row is None:
                sys.exit("Không tìm thấy thông báo để gửi lại.")
            events = [json.loads(row[0])]
            verb = "Đã GỬI LẠI"

    connection = connect()
    try:
        channel = connection.channel()
        exchange = declare_exchange(channel, args.lab)
        channel.confirm_delivery()  # chờ broker xác nhận đã nhận message
        for event in events:
            publish(channel, exchange, event, verb)
    except pika.exceptions.UnroutableError:
        sys.exit("Chưa có queue nào bind vào exchange nên message bị trả lại. "
                 "Hãy bật subscriber ít nhất một lần, rồi dùng lệnh resend.")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
