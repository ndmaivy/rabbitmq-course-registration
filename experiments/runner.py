"""Công cụ cho các script thực nghiệm: chạy chương trình con, gom log, kiểm tra kết quả."""

import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from common import connect, queue_name  # noqa: E402
from reset import reset_lab  # noqa: E402

TIMEOUT = 20


class Program:
    """Một chương trình chạy trong tiến trình riêng, log được in ra ngay khi có."""

    def __init__(self, args):
        self.lines = []
        print(f"$ python -m {' '.join(args)}", flush=True)
        self.process = subprocess.Popen(
            [sys.executable, "-u", "-m", *args], cwd=ROOT, encoding="utf-8",
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        for line in self.process.stdout:
            self.lines.append(line.rstrip())
            print("   " + line.rstrip(), flush=True)

    def count(self, text):
        return sum(text in line for line in self.lines)

    def wait_for(self, text, times=1):
        wait_until(lambda: self.count(text) >= times, f"log '{text}' x{times}")

    def stop(self):
        if self.process.poll() is None:
            self.process.terminate()
        self.process.wait(timeout=TIMEOUT)
        self.reader.join(timeout=TIMEOUT)


class Lab:
    """Môi trường riêng của một thực nghiệm; được reset sạch trước khi chạy."""

    def __init__(self, name, title):
        self.name = name
        self.programs = []
        print(f"\n{'=' * 70}\n{title}\n{'=' * 70}", flush=True)
        reset_lab(name)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        for program in self.programs:
            program.stop()

    def start(self, service, *options):
        """Bật subscriber và đợi đến khi queue đã được bind."""
        program = Program([f"services.{service}_service", "--lab", self.name, *options])
        self.programs.append(program)
        program.wait_for("Đang chờ message")
        return program

    def registration(self, *args):
        """Chạy chương trình Đăng ký (chạy xong tự thoát), trả về các event_id đã gửi."""
        program = Program(["registration", "--lab", self.name, *args])
        program.process.wait(timeout=TIMEOUT)
        program.reader.join(timeout=TIMEOUT)
        check(program.process.returncode == 0, "Đăng ký gửi thành công")
        return [line.split("event_id=")[1].split()[0] for line in program.lines if "event_id=" in line]

    def queue_state(self, service):
        """(số message đang chờ, số consumer) của một queue."""
        connection = connect()
        state = connection.channel().queue_declare(
            queue=queue_name(self.name, service), passive=True).method
        connection.close()
        return state.message_count, state.consumer_count


def wait_until(condition, description):
    deadline = time.monotonic() + TIMEOUT
    while not condition():
        if time.monotonic() > deadline:
            raise SystemExit(f"THẤT BẠI: quá {TIMEOUT}s khi đợi {description}")
        time.sleep(0.1)


def check(condition, description):
    """Kiểm tra một điều kiện và in kết quả; dừng ngay nếu sai."""
    print(f"{'[ĐẠT]' if condition else '[THẤT BẠI]'} {description}", flush=True)
    if not condition:
        raise SystemExit(1)
