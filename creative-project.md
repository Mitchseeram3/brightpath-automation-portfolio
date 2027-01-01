# From founder to engineer: building AI workflows people can trust

**Mitchell J. Seeram** · Western Governors University, M.S. Computer Science (Computing Systems), expected Spring 2028  
Creative project for OpenSesame's Summer 2027 Software Engineering Internship

## Where I want to go

Running BrightPath Divorce Services taught me that useful software starts with a real person's problem. I began using AI to turn repeated administrative tasks into workflows, and now I am pursuing a computer science master's degree to understand the engineering behind those systems more deeply.

OpenSesame is an appealing next step because its engineers work on both learning technology and AI-driven automation. Its culture of pair programming and continuous learning would help me grow from an AI-assisted builder into a stronger, more independent software engineer. I want to learn how experienced engineers write, review, test and deploy reliable code in a team.

## What I bring

My background combines entrepreneurship, customer-facing work and a willingness to learn by building. At BrightPath, I defined operational requirements, mapped workflows, directed AI-assisted implementation, participated in testing and reviewed the results. A workflow isn't finished simply because automation runs once: it has to handle mistakes, retries and people changing their minds.

I bring that customer perspective to OpenSesame, along with an interest in helping employees use AI without losing the ability to understand, challenge or improve what it produces.

## Show, don't tell: a human-in-the-loop approval workflow

**Problem:** AI-assisted communications can contain errors or become outdated before a message is approved. I wanted a person to be able to edit and approve the exact version, with a record of that decision rather than an unchecked automated send.

**Approach:** I directed an AI-assisted pilot that explored versioned review and approval controls. The runnable demonstration in this portfolio is a sanitized, offline reconstruction of that pattern, implemented with AI assistance in Python and SQLite. It neither generates nor sends real messages.

```mermaid
flowchart TD
    A[Draft version 1] --> B[Human review]
    B --> C[New draft version 2]
    C --> D{Which version is approved?}
    D -->|Version 1| E[Reject stale action]
    D -->|Version 2| F[Record exact approved text]
    F --> G[Audit receipt]
```

**Try the demo:** From the [portfolio repository](README.md), run these commands with Python 3.11 or newer:

```sh
python -m brightpath_demo
python -m unittest discover -s tests -v
```

| Scenario | Demo result |
| --- | --- |
| A newer draft exists and the original draft is approved | `stale_or_closed` — blocked |
| The current draft is approved with edited text | `approved` — exact text recorded |
| Two approvals compete for one review item | Only one audit record, verified by the test suite |

Explore [the approval module](brightpath_demo/approval.py) and [the tests](tests/test_workflows.py). The full portfolio contains four offline workflow demos and 26 automated tests. I use them to study ordinary operations and failure cases, including competing approvals and duplicate missed-call reservations.

**What I learned:** AI can help generate and iterate on an implementation, but acceptance rules still need to be explicit. I focus on what should happen, what must never happen, and how to verify the difference. I am continuing to study the code and deepen my own programming skills. The offline demo does not implement authentication, model calls or live dispatch, and it is not a production-ready AI messaging system.

## What excites me about AI and learning

I see a connection between this workflow and OpenSesame's Simon course builder: AI can help turn an organization's existing knowledge into training, while people can review the resulting content for accuracy and relevance.

An idea I would like to explore is a **review-to-learning loop**: when a reviewer corrects an AI-generated draft, turn a fictional or appropriately de-identified correction into a small training example explaining what went wrong and why the corrected answer is better. Teams could learn from decisions rather than simply approving or rejecting content. This is a proposed idea, not a completed feature or a claim about Simon's existing capabilities.

I want to build tools that help people learn and work alongside AI, with reliable technical foundations and room for human judgment.

---

*This project walkthrough and its sanitized coding examples were prepared with AI assistance. The repository contains no real customer records, private production source, credentials, or live integrations.*
