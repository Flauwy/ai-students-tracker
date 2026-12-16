from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from app import db, tools
from app.config import settings
from app.domain import service


class ToolSchemaTest(unittest.TestCase):
    def test_subject_enum_is_built_from_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.db"
            db.init_db(path)
            with db.session(path) as conn:
                subjects = service.subjects(conn)

            schemas = tools.schemas(subjects)
            slots_schema = next(
                s for s in schemas if s["function"]["name"] == "list_available_slots"
            )
            subject = slots_schema["function"]["parameters"]["properties"]["subject"]
            self.assertEqual(subject["enum"], subjects)

    def test_empty_subjects_means_no_enum(self) -> None:
        schemas = tools.schemas([])
        slots_schema = next(s for s in schemas if s["function"]["name"] == "list_available_slots")
        subject = slots_schema["function"]["parameters"]["properties"]["subject"]
        self.assertNotIn("enum", subject)


class CallToolTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "test.db"
        db.init_db(self.path)
        self._patch = mock.patch.object(db, "settings", replace(settings, db_path=self.path))
        self._patch.start()

    def tearDown(self) -> None:
        self._patch.stop()
        self._tmp.cleanup()

    def test_whoami_returns_current_student(self) -> None:
        payload = tools.call_tool("whoami", {}, student_id=1)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["student"]["student_id"], 1)
        self.assertEqual(payload["student"]["login"], "ivan")
        self.assertTrue(payload["subjects"])

    def test_list_my_labs(self) -> None:
        payload = tools.call_tool("list_my_labs", {}, student_id=1)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["labs"])

    def test_student_id_from_arguments_is_ignored(self) -> None:
        payload = tools.call_tool("whoami", {"student_id": 2, "student": "maria"}, student_id=1)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["student"]["student_id"], 1)

    def test_book_slot_uses_bound_student(self) -> None:
        with db.session(self.path) as conn:
            slot = service.free_slots(conn, "Архитектура ИС")[0]

        payload = tools.call_tool(
            "book_slot", {"slot_id": slot["slot_id"], "student_id": 2}, student_id=1
        )
        self.assertTrue(payload["ok"], payload)

        with db.session(self.path) as conn:
            row = conn.execute(
                "SELECT booked_by_student_id FROM slots WHERE slot_id = ?", (slot["slot_id"],)
            ).fetchone()
            self.assertEqual(row["booked_by_student_id"], 1)

    def test_cannot_cancel_foreign_booking(self) -> None:
        payload = tools.call_tool("cancel_booking", {"slot_id": 5}, student_id=2)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["code"], "not_owner")

    def test_unknown_tool(self) -> None:
        payload = tools.call_tool("drop_database", {}, student_id=1)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["code"], "unknown_tool")

    def test_bad_slot_id(self) -> None:
        payload = tools.call_tool("book_slot", {"slot_id": "abc"}, student_id=1)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["code"], "bad_arguments")

    def test_unknown_subject(self) -> None:
        payload = tools.call_tool("list_available_slots", {"subject": "Астрофизика"}, student_id=1)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["code"], "unknown_subject")
        self.assertTrue(payload["allowed_subjects"])


if __name__ == "__main__":
    unittest.main()
