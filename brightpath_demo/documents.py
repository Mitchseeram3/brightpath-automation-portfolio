"""Model document manifests, content identity and ordered signers offline."""
from dataclasses import dataclass
import hashlib


@dataclass(frozen=True)
class Document:
    name: str
    content: bytes
    pages: int
    signer: str
    notary_pages: tuple[int, ...] = ()


def validate_manifest(documents: list[Document], expected: set[str]) -> dict:
    """Require a complete set, valid page bounds and allowed signer roles."""
    names = [doc.name for doc in documents]
    if not expected or len(names) != len(set(names)) or set(names) != expected:
        raise ValueError("Missing, unexpected or duplicate document")
    manifest = {}
    for doc in documents:
        if doc.pages < 1 or not doc.content or doc.signer not in {"first", "second"}:
            raise ValueError("Invalid document metadata")
        if any(p < 1 or p > doc.pages for p in doc.notary_pages):
            raise ValueError("Notary page outside document bounds")
        if len(doc.notary_pages) != len(set(doc.notary_pages)):
            raise ValueError("Duplicate notary page")
        manifest[doc.name] = {
            "sha256": hashlib.sha256(doc.content).hexdigest(),
            "signer": doc.signer,
            "notary_pages": doc.notary_pages,
        }
    return manifest


def next_signer(completed: set[str]) -> str | None:
    """Keep second signer behind first; no external signature requests."""
    if not completed <= {"first", "second"} or ("second" in completed and "first" not in completed):
        raise ValueError("Invalid signing state")
    return "first" if "first" not in completed else "second" if "second" not in completed else None


def print_plan(manifest: dict, signed_hashes: dict, completed: set[str]) -> list[tuple[str, int]]:
    """Release only specified pages from the exact reviewed artifact set.

    This simplified model binds receipts to reviewed bytes. A live signature
    provider changes bytes; production would validate original-to-signed
    lineage and signed-file hashes separately. Nothing is actually printed.
    """
    if next_signer(completed) is not None:
        raise ValueError("All signers must complete")
    if set(signed_hashes) != set(manifest):
        raise ValueError("Incomplete receipt set")
    if any(signed_hashes[name] != data["sha256"] for name, data in manifest.items()):
        raise ValueError("Artifact mismatch")
    return [(name, p) for name in sorted(manifest) for p in manifest[name]["notary_pages"]]
