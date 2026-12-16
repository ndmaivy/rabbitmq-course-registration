"""Kiểm tra logic học phí và tính nguyên tử của transaction (không cần RabbitMQ)."""

import sqlite3
import unittest

from services.tuition_service import add_tuition, create_tables

EVENT = {"event_id": "e1", "student_id": "SV001", "course_id": "INT101", "credits": 3}


class TuitionTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        create_tables(self.db)
        self.addCleanup(self.db.close)

    def test_duplicate_is_charged_once(self):
        self.assertEqual(add_tuition(self.db, EVENT), (True, 1_500_000))
        self.assertEqual(add_tuition(self.db, EVENT), (False, 1_500_000))

    def test_without_idempotency_is_charged_twice(self):
        add_tuition(self.db, EVENT, idempotent=False)
        self.assertEqual(add_tuition(self.db, EVENT, idempotent=False), (True, 3_000_000))

    def test_failure_rolls_back_event_id_too(self):
        # Giả lập lỗi đúng lúc cộng tiền, sau khi event_id đã được INSERT
        self.db.execute("CREATE TRIGGER boom BEFORE INSERT ON tuition "
                        "BEGIN SELECT RAISE(ABORT, 'boom'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            add_tuition(self.db, EVENT)
        count, = self.db.execute("SELECT COUNT(*) FROM processed_events").fetchone()
        self.assertEqual(count, 0)

        # Khi message được giao lại, học phí vẫn được cộng bình thường
        self.db.execute("DROP TRIGGER boom")
        self.assertEqual(add_tuition(self.db, EVENT), (True, 1_500_000))


if __name__ == "__main__":
    unittest.main()
