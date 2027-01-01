"""A small in-memory intake-to-workbook model; no cloud services."""
from dataclasses import dataclass, asdict
import hashlib
import json


@dataclass(frozen=True)
class Intake:
    record_id: str
    customer_alias: str
    service: str


def create_workbook(intake: Intake, store: dict) -> dict:
    """Validate inputs, make a deterministic ID and refuse conflicting replays."""
    if not all(isinstance(v, str) and v.strip() for v in asdict(intake).values()):
        raise ValueError("Missing required intake data")
    if intake.service not in {"standard", "extended"}:
        raise ValueError("Unsupported service")
    fingerprint = hashlib.sha256(
        json.dumps(asdict(intake), sort_keys=True).encode()
    ).hexdigest()
    previous = store.get(intake.record_id)
    if previous:
        if previous["fingerprint"] != fingerprint:
            raise ValueError("Changed intake requires manual review")
        return previous.copy()

    workbook = {
        "workbook_id": "demo-" + hashlib.sha256(intake.record_id.encode()).hexdigest()[:12],
        "fingerprint": fingerprint,
        "status": "review_required",
        "service": intake.service,
    }
    store[intake.record_id] = workbook
    return workbook.copy()


def request_generation(workbook: dict, owner_approved: bool) -> dict:
    """Model a manual gate: return a request, rather than generating documents."""
    if not owner_approved or workbook["status"] != "review_required":
        raise ValueError("Owner review required")
    return {
        "workbook_id": workbook["workbook_id"],
        "request_id": workbook["fingerprint"],
        "status": "queued",
    }
