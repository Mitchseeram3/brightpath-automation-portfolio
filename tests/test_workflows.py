import concurrent.futures
from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from brightpath_demo import approval, documents, intake, missed_calls


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.store = {}
        self.record = intake.Intake("DEMO-1", "Example Customer", "standard")

    def test_repeat_creates_one_workbook(self):
        first = intake.create_workbook(self.record, self.store)
        self.assertEqual(first, intake.create_workbook(self.record, self.store))
        self.assertEqual(len(self.store), 1)

    def test_changed_intake_requires_review(self):
        intake.create_workbook(self.record, self.store)
        with self.assertRaises(ValueError):
            intake.create_workbook(replace(self.record, service="extended"), self.store)

    def test_missing_data(self):
        with self.assertRaises(ValueError):
            intake.create_workbook(replace(self.record, customer_alias=" "), self.store)
        self.assertFalse(self.store)

    def test_unsupported_service(self):
        with self.assertRaises(ValueError):
            intake.create_workbook(replace(self.record, service="unknown"), self.store)

    def test_manual_gate(self):
        workbook = intake.create_workbook(self.record, self.store)
        with self.assertRaises(ValueError):
            intake.request_generation(workbook, False)
        self.assertEqual(intake.request_generation(workbook, True)["status"], "queued")


class DocumentTests(unittest.TestCase):
    def setUp(self):
        self.docs = [
            documents.Document("request", b"Fictional A", 3, "first", (3,)),
            documents.Document("acknowledgment", b"Fictional B", 2, "second", (2,)),
        ]
        self.expected = {"request", "acknowledgment"}

    def test_complete_manifest(self):
        manifest = documents.validate_manifest(self.docs, self.expected)
        self.assertEqual(set(manifest), self.expected)
        self.assertEqual(len(manifest["request"]["sha256"]), 64)

    def test_missing_document(self):
        with self.assertRaises(ValueError):
            documents.validate_manifest(self.docs[:1], self.expected)

    def test_duplicate_document(self):
        with self.assertRaises(ValueError):
            documents.validate_manifest(self.docs + [self.docs[0]], self.expected)

    def test_page_bounds(self):
        with self.assertRaises(ValueError):
            documents.validate_manifest([replace(self.docs[0], notary_pages=(4,)), self.docs[1]], self.expected)

    def test_signer_order(self):
        self.assertEqual(documents.next_signer(set()), "first")
        self.assertEqual(documents.next_signer({"first"}), "second")
        self.assertIsNone(documents.next_signer({"first", "second"}))
        with self.assertRaises(ValueError):
            documents.next_signer({"second"})

    def test_print_requires_all_signers(self):
        manifest = documents.validate_manifest(self.docs, self.expected)
        hashes = {name: data["sha256"] for name, data in manifest.items()}
        with self.assertRaises(ValueError):
            documents.print_plan(manifest, hashes, {"first"})

    def test_print_rejects_changed_hash(self):
        manifest = documents.validate_manifest(self.docs, self.expected)
        hashes = {name: data["sha256"] for name, data in manifest.items()}
        hashes["request"] = "changed"
        with self.assertRaises(ValueError):
            documents.print_plan(manifest, hashes, {"first", "second"})

    def test_print_only_allowed_pages(self):
        manifest = documents.validate_manifest(self.docs, self.expected)
        self.assertEqual(
            documents.print_plan(manifest, {k: v["sha256"] for k, v in manifest.items()}, {"first", "second"}),
            [("acknowledgment", 2), ("request", 3)],
        )


class CallTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        missed_calls.setup(self.conn)
        self.call = missed_calls.Call("S1", "C1", 1000, True, False, True, True)

    def test_timing_boundaries(self):
        self.assertFalse(missed_calls.eligible(self.call, 1119))
        self.assertTrue(missed_calls.eligible(self.call, 1120))
        self.assertTrue(missed_calls.eligible(self.call, 1900))
        self.assertFalse(missed_calls.eligible(self.call, 1901))

    def test_answered_returned_or_ambiguous_calls_are_blocked(self):
        for kwargs in [{"missed": False}, {"connected_or_called_back": True}, {"identity_unambiguous": False}, {"consent": False}]:
            with self.subTest(kwargs=kwargs):
                self.assertFalse(missed_calls.reserve(self.conn, replace(self.call, **kwargs), 1150))
        self.assertEqual(self.conn.execute("SELECT count(*) FROM reservations").fetchone()[0], 0)

    def test_duplicate_session(self):
        self.assertTrue(missed_calls.reserve(self.conn, self.call, 1150))
        self.assertFalse(missed_calls.reserve(self.conn, self.call, 1150))

    def test_caller_cooldown_and_independent_caller(self):
        self.assertTrue(missed_calls.reserve(self.conn, self.call, 1150))
        self.assertFalse(missed_calls.reserve(self.conn, replace(self.call, session_id="S2"), 1150))
        self.assertTrue(missed_calls.reserve(self.conn, replace(self.call, session_id="S3", caller_key="C2"), 1150))

    def test_cooldown_expiry(self):
        self.assertTrue(missed_calls.reserve(self.conn, self.call, 1150))
        now = 1150 + 86400
        self.assertTrue(missed_calls.reserve(self.conn, replace(self.call, session_id="S2", ended_at=now - 120), now))

    def test_concurrent_claims_same_caller(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"
            conn = sqlite3.connect(path)
            missed_calls.setup(conn)
            conn.close()
            barrier = threading.Barrier(2)
            def attempt(session):
                db = sqlite3.connect(path, timeout=5)
                try:
                    barrier.wait(timeout=5)
                    return missed_calls.reserve(db, replace(self.call, session_id=session), 1150)
                finally:
                    db.close()
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(sorted(pool.map(attempt, ["S1", "S2"])), [False, True])


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        approval.setup(self.conn)
        approval.submit(self.conn, "R1", 1, "Draft")

    def test_exact_text_recorded(self):
        self.assertEqual(approval.approve(self.conn, "R1", 1, "A1", "Edited text"), "approved")
        self.assertEqual(self.conn.execute("SELECT approved_text FROM audit").fetchone()[0], "Edited text")

    def test_stale_version(self):
        self.assertTrue(approval.submit(self.conn, "R1", 2, "Newer"))
        self.assertFalse(approval.submit(self.conn, "R1", 1, "Older"))
        self.assertEqual(approval.approve(self.conn, "R1", 1, "A1", "Old"), "stale_or_closed")

    def test_repeated_action(self):
        self.assertEqual(approval.approve(self.conn, "R1", 1, "A1", "Text"), "approved")
        self.assertEqual(approval.approve(self.conn, "R1", 1, "A1", "Text"), "replayed")
        self.assertEqual(approval.approve(self.conn, "R1", 1, "A1", "Different"), "action_conflict")
        self.assertEqual(self.conn.execute("SELECT count(*) FROM audit").fetchone()[0], 1)

    def test_double_approval_and_closed_item(self):
        self.assertEqual(approval.approve(self.conn, "R1", 1, "A1", "Text"), "approved")
        self.assertEqual(approval.approve(self.conn, "R1", 1, "A2", "Text"), "stale_or_closed")
        self.assertFalse(approval.submit(self.conn, "R1", 2, "New"))

    def test_dismissal_does_not_affect_other_item(self):
        approval.submit(self.conn, "R2", 1, "Independent")
        self.assertTrue(approval.dismiss(self.conn, "R1", 1))
        self.assertEqual(approval.approve(self.conn, "R1", 1, "A1", "Text"), "stale_or_closed")
        self.assertEqual(approval.approve(self.conn, "R2", 1, "A2", "Text"), "approved")

    def test_blank_text_rejected(self):
        with self.assertRaises(ValueError):
            approval.approve(self.conn, "R1", 1, "A1", " ")

    def test_concurrent_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"
            db = sqlite3.connect(path)
            approval.setup(db)
            approval.submit(db, "R1", 1, "Draft")
            db.close()
            barrier = threading.Barrier(2)
            def attempt(action):
                conn = sqlite3.connect(path, timeout=5)
                try:
                    barrier.wait(timeout=5)
                    return approval.approve(conn, "R1", 1, action, "Text")
                finally:
                    conn.close()
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(sorted(pool.map(attempt, ["A1", "A2"])), ["approved", "stale_or_closed"])
            db = sqlite3.connect(path)
            try:
                self.assertEqual(db.execute("SELECT count(*) FROM audit").fetchone()[0], 1)
            finally:
                db.close()


if __name__ == "__main__":
    unittest.main()
