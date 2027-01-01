"""Run all four fictional demos using only a local temporary database."""
import sqlite3
from . import intake, documents, missed_calls, approval


def main() -> None:
    store = {}
    example = intake.Intake("DEMO-001", "Example Customer", "standard")
    workbook = intake.create_workbook(example, store)
    assert intake.create_workbook(example, store) == workbook
    print("1. Intake:", intake.request_generation(workbook, True)["status"], "- one workbook")

    docs = [
        documents.Document("request", b"Fictional draft A", 3, "first", (3,)),
        documents.Document("acknowledgment", b"Fictional draft B", 2, "second", (2,)),
    ]
    manifest = documents.validate_manifest(docs, {"request", "acknowledgment"})
    print("2. Documents: next signer", documents.next_signer(set()))
    print("   Print plan:", documents.print_plan(
        manifest, {name: data["sha256"] for name, data in manifest.items()}, {"first", "second"}
    ))

    with sqlite3.connect(":memory:") as conn:
        missed_calls.setup(conn)
        call = missed_calls.Call("SESSION-1", "CALLER-A", 1000, True, False, True, True)
        print("3. Missed call: first claim", missed_calls.reserve(conn, call, 1150),
              "- duplicate", missed_calls.reserve(conn, call, 1150))
        approval.setup(conn)
        approval.submit(conn, "REVIEW-1", 1, "Fictional draft.")
        approval.submit(conn, "REVIEW-1", 2, "Updated fictional draft.")
        print("4. Approval: stale", approval.approve(conn, "REVIEW-1", 1, "ACTION-1", "Old text."))
        print("   Current:", approval.approve(conn, "REVIEW-1", 2, "ACTION-2", "Edited exact text."))
    print("No external services contacted; no documents, messages or print jobs sent.")


if __name__ == "__main__":
    main()
