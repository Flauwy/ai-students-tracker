from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from app import db
from app.domain import service


class BookingTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "test.db"
        db.init_db(self.path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _session(self):
        return db.session(self.path)

    def _free_slot(self, conn, lab_id: int) -> dict:
        return next(slot for slot in service.free_slots(conn) if slot["lab_id"] == lab_id)

    def test_booking_marks_lab_as_booked(self) -> None:
        with self._session() as conn:
            slot = self._free_slot(conn, 102)
            outcome = service.book_slot(conn, 2, slot["slot_id"])
            self.assertTrue(outcome.ok, outcome.message)

            labs = {lab["lab_id"]: lab for lab in service.student_labs(conn, 2)}
            self.assertEqual(labs[102]["status"], "записан")

    def test_slot_disappears_from_free_list(self) -> None:
        with self._session() as conn:
            slot = self._free_slot(conn, 101)
            service.book_slot(conn, 1, slot["slot_id"])
            free_ids = {s["slot_id"] for s in service.free_slots(conn)}
            self.assertNotIn(slot["slot_id"], free_ids)

    def test_second_student_gets_slot_taken(self) -> None:
        with self._session() as conn:
            slot = self._free_slot(conn, 101)
            first = service.book_slot(conn, 1, slot["slot_id"])
            second = service.book_slot(conn, 2, slot["slot_id"])
            self.assertTrue(first.ok)
            self.assertFalse(second.ok)
            self.assertEqual(second.code, "slot_taken")

    def test_repeat_booking_is_idempotent(self) -> None:
        with self._session() as conn:
            slot = self._free_slot(conn, 101)
            service.book_slot(conn, 1, slot["slot_id"])
            again = service.book_slot(conn, 1, slot["slot_id"])
            self.assertTrue(again.ok)
            self.assertEqual(again.code, "already_booked")

    def test_booking_unknown_slot(self) -> None:
        with self._session() as conn:
            outcome = service.book_slot(conn, 1, 99999)
            self.assertFalse(outcome.ok)
            self.assertEqual(outcome.code, "slot_not_found")

    def test_booking_after_deadline(self) -> None:
        past = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
        future = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d %H:%M")
        with self._session() as conn:
            conn.execute("UPDATE labs SET deadline = ? WHERE lab_id = 102", (past,))
            conn.execute("UPDATE slots SET date_time = ? WHERE lab_id = 102", (future,))
            slot = self._free_slot(conn, 102)
            outcome = service.book_slot(conn, 2, slot["slot_id"])
            self.assertFalse(outcome.ok)
            self.assertEqual(outcome.code, "deadline_passed")

    def test_cancel_frees_slot_and_reverts_status(self) -> None:
        with self._session() as conn:
            slot = self._free_slot(conn, 102)
            service.book_slot(conn, 2, slot["slot_id"])
            outcome = service.cancel_booking(conn, 2, slot["slot_id"])
            self.assertTrue(outcome.ok, outcome.message)

            free_ids = {s["slot_id"] for s in service.free_slots(conn)}
            self.assertIn(slot["slot_id"], free_ids)
            labs = {lab["lab_id"]: lab for lab in service.student_labs(conn, 2)}
            self.assertEqual(labs[102]["status"], "не сдано")

    def test_cannot_cancel_foreign_booking(self) -> None:
        with self._session() as conn:
            slot = self._free_slot(conn, 101)
            service.book_slot(conn, 1, slot["slot_id"])
            outcome = service.cancel_booking(conn, 2, slot["slot_id"])
            self.assertFalse(outcome.ok)
            self.assertEqual(outcome.code, "not_owner")

    def test_booking_does_not_downgrade_passed_lab(self) -> None:
        with self._session() as conn:
            slot = self._free_slot(conn, 101)
            service.book_slot(conn, 1, slot["slot_id"])
            labs = {lab["lab_id"]: lab for lab in service.student_labs(conn, 1)}
            self.assertEqual(labs[101]["status"], "сдано")
            self.assertEqual(labs[101]["grade"], 5)

    def test_subject_filter(self) -> None:
        with self._session() as conn:
            slots = service.free_slots(conn, "Машинное обучение")
            self.assertTrue(slots)
            self.assertTrue(all(s["subject"] == "Машинное обучение" for s in slots))

    def test_overdue_flag(self) -> None:
        with self._session() as conn:
            conn.execute("UPDATE labs SET deadline = '2000-01-01 00:00' WHERE lab_id = 102")
            labs = {lab["lab_id"]: lab for lab in service.student_labs(conn, 2)}
            self.assertTrue(labs[102]["overdue"])


if __name__ == "__main__":
    unittest.main()
