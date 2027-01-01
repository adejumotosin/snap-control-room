from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from phase6_governance.audit.audit_logger import (
    GENESIS_HASH,
    append_audit_event,
    create_audit_event,
    verify_audit_log,
)


class AuditChainTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.log = Path(self.temp.name) / "audit.jsonl"
        for index in range(3):
            append_audit_event(create_audit_event(f"event_{index}", [], []), self.log)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _lines(self) -> list[dict]:
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def _write(self, events: list[dict]) -> None:
        self.log.write_text("".join(json.dumps(event, sort_keys=True) + "\n" for event in events), encoding="utf-8")

    def test_chain_links_each_event(self) -> None:
        events = self._lines()
        self.assertEqual(events[0]["prev_hash"], GENESIS_HASH)
        for previous, current in zip(events, events[1:]):
            self.assertEqual(current["prev_hash"], previous["event_hash"])
        report = verify_audit_log(self.log)
        self.assertTrue(report["valid"])
        self.assertEqual(report["events"], 3)
        self.assertEqual(report["head_hash"], events[-1]["event_hash"])

    def test_edit_is_detected(self) -> None:
        events = self._lines()
        events[1]["approval_status"] = "approved"
        self._write(events)
        report = verify_audit_log(self.log)
        self.assertFalse(report["valid"])
        self.assertEqual(report["errors"][0]["line"], 2)

    def test_deletion_is_detected(self) -> None:
        events = self._lines()
        self._write([events[0], events[2]])
        self.assertFalse(verify_audit_log(self.log)["valid"])

    def test_reordering_is_detected(self) -> None:
        events = self._lines()
        self._write([events[1], events[0], events[2]])
        self.assertFalse(verify_audit_log(self.log)["valid"])

    def test_refuses_to_extend_unchained_log(self) -> None:
        legacy = Path(self.temp.name) / "legacy.jsonl"
        legacy.write_text(json.dumps({"event_type": "old"}) + "\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            append_audit_event(create_audit_event("new", [], []), legacy)


if __name__ == "__main__":
    unittest.main()
