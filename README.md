# BrightPath automation portfolio

**Mitchell J. Seeram** — founder, BrightPath Divorce Services; M.S. Computer Science (Computing Systems) student, Western Governors University.

I work on AI-assisted business automation for a document-preparation business. My role in the underlying projects has included defining requirements, mapping workflows, making operational decisions, directing AI-assisted implementation, participating in tests, and reviewing results. These four small Python demonstrations are new, sanitized educational reconstructions built with AI assistance. They are not the production codebase.

## What you can run

Everything is fictional, offline and dependency-free (Python 3.11+). There are no API keys, real documents, contact details, external API calls, AI model endpoints or customer records.

```bash
python -m brightpath_demo
python -m unittest discover -s tests -v
```

The local suite passed 26 tests, including two concurrent-writer scenarios. The included GitHub Actions workflow is configured to run the suite on Python 3.11, 3.12 and 3.13.

## Selected projects

| Project | Demonstration | Engineering topics |
|---|---|---|
| [Intake orchestrator](brightpath_demo/intake.py) | Validate fictional intake, create one workbook record, require owner approval | Data validation, deterministic IDs, idempotency |
| [Document pipeline](brightpath_demo/documents.py) | Validate manifest, sequence signers, release allowed print pages | Hash integrity, state transitions, fail-closed logic |
| [Missed-call reservation](brightpath_demo/missed_calls.py) | Filter calls and reserve a message once | Event processing, consent checks, transactional concurrency |
| [Human-in-the-loop approval](brightpath_demo/approval.py) | Submit versioned drafts, approve exact text, dismiss or reject stale actions | State machines, versioning, audit integrity, SQL |
| [Tests](tests/test_workflows.py) | Reproduce expected and rejected cases | Unit tests, boundary conditions, concurrent writers |

### 1. Intake and workflow orchestration

```mermaid
flowchart LR
  A[Intake record] --> B[Validate fields]
  B --> C[Check immutable record ID]
  C --> D[Create or reuse workbook model]
  D --> E[Owner approval]
  E --> F[Generation request]
```

**Business context:** A CRM-backed form intake was linked to a per-case Google workbook and an Apps Script request queue. Duplicates and missing information were operational concerns.

**Demo:** A frozen dataclass represents the intake. The record ID is the store key; a SHA-256 fingerprint identifies the submitted values. Repeating identical input reuses the record; changed values require review instead of silently overwriting it. A manual gate creates the queue request.

**Limitations:** The store is a Python dictionary, not Airtable or Google Sheets; it is not durable and not safe for concurrent writers. A production adaptation requires database uniqueness, transactional creation, validation and reconciliation of asynchronous provider calls.

### 2. Document generation and e-signatures

```mermaid
flowchart LR
  A[Fictional artifact set] --> B[Manifest and hash validation]
  B --> C[First signer]
  C --> D[Second signer]
  D --> E[Verify approved artifact identities]
  E --> F[Allowed print-page plan]
```

**Business context:** The underlying workflow connects Google Sheets and Apps Script to a local Python worker, PDF validation, electronic signatures and selective physical printing.

**Demo:** Metadata and mock bytes represent fictional documents. The manifest refuses incomplete sets, invalid page ranges and duplicate documents. Ordered signer states and matching receipts are required before releasing a list of allowed pages.

**Limitations:** It does not render PDFs, contact a signature provider, or print. The same-byte receipt hash check is a simplified stand-in for an authenticated original-to-signed document lineage check. A real signature changes document bytes and needs separate verification of signed-file identity, signer and version.

### 3. Missed-call reservation

```mermaid
flowchart LR
  A[Fictional call event] --> B[Eligibility checks]
  B --> C[Atomic reservation]
  C --> D[Claimed once]
  B --> E[Blocked]
  C --> E
```

**Business context:** A call-routing automation needed to distinguish an unanswered call from a callback, consent failure or duplicate contact. The business explored a restricted Supabase/PostgreSQL ledger with controlled shadow testing.

**Demo:** A synthetic call must meet timing, identity, consent and no-callback checks. SQLite uses a primary key and an immediate transaction to serialize the cooldown check and insertion. The test suite attempts two simultaneous claims for the same caller.

**Limitations:** A claim is not a sent message. The demo has no provider delivery, status reconciliation, live clock, background retries or real call events. SQLite is a local teaching substitute for the production database.

### 4. AI review and owner approval

```mermaid
flowchart LR
  A[Fictional draft version] --> B[Pending review]
  B --> C[Owner approves exact text]
  B --> D[Dismiss]
  C --> E[Conditional state update]
  E --> F[Audit receipt]
```

**Business context:** The communications pilot tested inline editing and owner-only review with isolated version and approval controls. No end-to-end production delivery is claimed here.

**Demo:** A pending item's version can advance; an approval must match the current version and pending state. The exact approved text and hash are inserted in an audit record in the same transaction. Replay of the same action is distinguishable from an action-ID conflict. Parallel approval tests require exactly one audit record.

**Limitations:** There is no user-authentication layer, AI generation, UI or dispatch endpoint in this offline model. In a live system, authenticating reviewers and validating source account/thread, consent, current message version and provider result would all be required.

## How to evaluate the work

Review `tests/test_workflows.py` alongside each module. All demos have a happy path and failure paths, and the two database modules have a reproducible competing-writer test. More advanced work would replace the local models with isolated services, explicit provider adapters, authenticated endpoints and structured observability. I am using these examples to study the underlying code and learn to make and test modifications independently.

The private business repository, real client material, workflows, credentials and production configurations are not included.
