"""Phần dùng chung: kết nối RabbitMQ, khai báo exchange/queue, vòng lặp nhận message."""

import argparse
import json
import os
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pika

# Để in được tiếng Việt trên mọi terminal (kể cả khi output bị chuyển hướng trên Windows)
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

AMQP_URL = os.environ.get("AMQP_URL", "amqp://guest:guest@127.0.0.1:5672/%2F")
DATA_DIR = Path(__file__).resolve().parent / "data"
FIELDS = ("event_id", "student_id", "course_id", "credits")


def log(tag, text):
    """In một dòng log có giờ và tên chương trình, dễ đọc khi chụp màn hình."""
    print(f"{datetime.now():%H:%M:%S} [{tag}] {text}", flush=True)


def lab_name(value):
    """Tên "lab" được dùng làm tiền tố exchange/queue và tên thư mục dữ liệu."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", value):
        raise argparse.ArgumentTypeError("lab chỉ gồm chữ, số, '-' hoặc '_'")
    return value


def base_parser(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--lab", type=lab_name, default="main",
                        help="không gian riêng cho mỗi thực nghiệm (mặc định: main)")
    return parser


def exchange_name(lab):
    return f"{lab}.course.registration"


def queue_name(lab, name):
    return f"{lab}.{name}"


def open_db(lab, name):
    directory = DATA_DIR / lab
    directory.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(directory / f"{name}.db")


def connect():
    try:
        return pika.BlockingConnection(pika.URLParameters(AMQP_URL))
    except pika.exceptions.AMQPConnectionError:
        sys.exit("Không kết nối được RabbitMQ. Hãy chạy: docker compose up -d --wait")


def declare_exchange(channel, lab):
    # fanout: chép mỗi message vào MỌI queue đang bind, không cần routing key
    exchange = exchange_name(lab)
    channel.exchange_declare(exchange=exchange, exchange_type="fanout", durable=True)
    return exchange


def decode(body):
    event = json.loads(body)
    if not isinstance(event, dict) or any(field not in event for field in FIELDS):
        raise ValueError(f"message phải có đủ các trường {FIELDS}")
    if type(event["credits"]) is not int or event["credits"] <= 0:
        raise ValueError("credits phải là số nguyên dương")
    return event


def run_subscriber(tag, service, lab, handle, shared=False):
    """Bind queue vào exchange rồi nhận message, ACK thủ công sau khi xử lý xong."""
    connection = connect()
    channel = connection.channel()
    exchange = declare_exchange(channel, lab)

    # Mỗi subscriber một queue riêng. shared=True chỉ dùng cho thí nghiệm câu 2.
    queue = queue_name(lab, "shared" if shared else service)
    # durable: queue vẫn tồn tại khi subscriber tắt hoặc RabbitMQ khởi động lại
    channel.queue_declare(queue=queue, durable=True)
    channel.queue_bind(queue=queue, exchange=exchange)
    # Mỗi lần chỉ giao 1 message chưa ACK cho một consumer
    channel.basic_qos(prefetch_count=1)

    def on_message(ch, method, properties, body):
        try:
            event = decode(body)
        except ValueError as error:
            log(tag, f"Bỏ message không hợp lệ: {error}")
            ch.basic_reject(method.delivery_tag, requeue=False)
            return

        log(tag, f"Nhận event_id={event['event_id']}")
        # Nếu handle() lỗi thì chương trình dừng khi CHƯA ACK, RabbitMQ sẽ giao lại
        handle(event)
        ch.basic_ack(method.delivery_tag)

    channel.basic_consume(queue=queue, on_message_callback=on_message, auto_ack=False)
    log(tag, f"Đang chờ message ở queue '{queue}' (Ctrl+C để tắt)")

    try:
        # Lặp từng giây để Ctrl+C có tác dụng ngay trên Windows
        while channel.consumer_tags:
            connection.process_data_events(time_limit=1)
        log(tag, "Queue đã bị xóa (reset), chương trình kết thúc.")
    except KeyboardInterrupt:
        log(tag, "Đã tắt.")
    finally:
        if connection.is_open:
            connection.close()
