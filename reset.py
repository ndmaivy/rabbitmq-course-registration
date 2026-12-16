"""Xóa queue, exchange và dữ liệu SQLite của MỘT lab, để chạy lại thực nghiệm từ đầu."""

import shutil

from common import DATA_DIR, base_parser, connect, exchange_name, log, queue_name

QUEUES = ("email", "tuition", "timetable", "statistics", "shared")


def reset_lab(lab):
    connection = connect()
    channel = connection.channel()
    for name in QUEUES:
        channel.queue_delete(queue=queue_name(lab, name))
    channel.exchange_delete(exchange=exchange_name(lab))
    connection.close()

    # Chỉ xóa đúng thư mục data/<lab> bên trong project
    directory = DATA_DIR / lab
    if directory.exists():
        shutil.rmtree(directory)
    log("RESET", f"Đã xóa queue, exchange và dữ liệu của lab '{lab}'")


if __name__ == "__main__":
    reset_lab(base_parser("Reset một lab").parse_args().lab)
