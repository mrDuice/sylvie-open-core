# Sylvie Open Core

**A privacy-first foundation for human-controlled AI-assisted work.**  
Local by design · Explicit approval · Reviewable work plans · No cloud dependency

![MIT License](https://img.shields.io/badge/license-MIT-2ea44f)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Local first](https://img.shields.io/badge/architecture-local%20first-0d9488)
![Project status](https://img.shields.io/badge/status-early%20development-orange)

## Overview

Sylvie is an ongoing personal AI assistant project exploring how a single assistant can support research, education, productivity and project coordination without handing unlimited control to a model.

**Sylvie Open Core** is its first public, independently runnable component. It extracts the planning and workspace-isolation concepts of the private project into a compact Python toolkit. The goal is to make the transition from an idea to an actionable plan **transparent, reproducible and explicitly authorized**.

This release is a local planner and approval engine, not the complete private Sylvie assistant. It does not call an AI model, control a computer, publish content, or connect to external accounts. Optional model integrations and a visual interface are future work.

## Why this project exists

Many AI workflows blur the line between asking a model for advice and letting it execute actions. Sylvie Open Core separates those stages. A draft is an editable proposal. Approval refers to a specific immutable revision. Only after an explicit approval does the local ledger create tasks.

This design is useful for educators organizing lessons, researchers planning experiments, developers coordinating work, and anyone who needs to turn ideas into trackable steps without surrendering control or uploading their private records.

## Demonstration

The following terminal views are rendered from real local CLI runs using fictional demonstration data. They are not mockups of a feature that has not been implemented.

![Actual local workflow: draft, review and approval](workflow-demo.png)

![Actual local test run and separate workspace](verification-demo.png)

## Core capabilities

| Capability | Current implementation |
| --- | --- |
| Structured plans | One to eight distinct, validated plain-text steps |
| Review and approval | Explicit approval with an exact SHA-256 content revision |
| Local memory | Persistent SQLite database stored on the user's computer |
| Workspace separation | Logical isolation for independent projects |
| Task dependencies | Linked tasks must be completed in order |
| Duplicate protection | Transactions prevent reusing an already approved draft |
| Event trail | Workspace-scoped record of draft, approval and completion actions |
| Offline execution | Python standard library; no API key or hosted service |
| Regression checks | Eight deterministic tests for approval, persistence, isolation, validation and ordering |

## Architecture

```mermaid
flowchart LR
    A[User idea] --> B[Validate and save draft]
    B --> C[Review exact revision]
    C --> D{Explicit approval?}
    D -- No --> B
    D -- Yes --> E[Atomic transaction]
    E --> F[Workspace task ledger]
    E --> G[Local event trail]
    F --> H[Respect dependencies]
```

The application separates planning from execution. The CLI accepts the user's input, validates it, and stores a proposal in the local ledger. The approval operation checks the workspace, draft identifier and revision inside a database transaction. Once the draft is approved, ordered tasks are created and the draft is consumed. The event trail supplies a simple record of these actions.

## Get started

### Requirements

- Python 3.10 or later
- No third-party Python packages
- No external API keys or paid accounts

```bash
git clone https://github.com/mrDuice/sylvie-open-core.git
cd sylvie-open-core
python -m unittest -v
```

### 1. Create a local plan

```bash
python -m sylvie_core --workspace teaching draft "Prepare a lesson" "Outline" "Verify examples" "Review worksheet"
```

The command returns a draft ID and revision, without creating any actual tasks.

### 2. Review pending drafts

```bash
python -m sylvie_core --workspace teaching drafts
```

After reviewing the title and ordered steps, copy the returned ID and revision.

### 3. Approve the exact plan

```bash
python -m sylvie_core --workspace teaching approve PLAN_ID REVISION
```

A different revision or a draft from another workspace is rejected. An approved draft cannot be approved twice.

### 4. Manage tasks

```bash
python -m sylvie_core --workspace teaching tasks
python -m sylvie_core --workspace teaching complete TASK_ID
python -m sylvie_core --workspace teaching events
```

Tasks with unfinished predecessors cannot be marked complete. Replace the placeholder with a task ID from your own workspace.

The default database is `~/.sylvie-core/ledger.sqlite`. Use `--db PATH` before a subcommand to select a different database.

## Testing and quality

Run the full deterministic suite locally:

```bash
python -m unittest -v
```

The initial implementation passes eight local tests covering:

- No task creation before approval
- Incorrect revision rejection
- Workspace isolation
- Single-use approval
- Dependency ordering
- Persistence across ledger instances
- Input validation
- Event trail isolation

These tests cover the public core's selected behavior. They do not establish production security, model intelligence, GUI performance, or a formal penetration test.

## Privacy and security model

- The core stores structured work data in a local file and does not send it to a cloud service.
- No arbitrary shell commands or external account operations are executed.
- Explicit, version-bound approval is required before converting a proposal into work items.
- Workspace isolation is **logical**, not a multi-tenant security boundary against a user with direct database access.
- The SQLite file is **not encrypted**. Limit filesystem access and use OS disk encryption when appropriate.
- Do not put credentials, student records, personal information or production configuration into public issues or commits.

## Roadmap

| Phase | Goal | Status |
| --- | --- | --- |
| 01 | Local reviewable planning core | Available |
| 02 | Expanded concurrency and database migration tests | Planned |
| 03 | Optional local model-adapter interface | Planned |
| 04 | Standalone graphical workspace | Planned |
| 05 | Reproducible releases and real-world community feedback | Planned |

These are development goals, not promised features. The public release will evolve independently of the private personal assistant.

## Contributing

Community feedback is welcome. If you encounter an issue, include your operating system, Python version, reproduction steps, expected result and actual behavior. For improvements, propose a small change with a deterministic test. Keep real private data out of examples.

## Maintainer

Created and maintained by **[mrDuice](https://github.com/mrDuice)** as an early public component of the ongoing Sylvie project.

## License

Distributed under the [MIT License](LICENSE).
