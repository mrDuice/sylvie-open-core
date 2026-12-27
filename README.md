# Sylvie Open Core

A small, privacy-first Python toolkit for reviewable local work plans. This is the initial open-source extraction of the planning and workspace-isolation concepts from the larger Sylvie personal assistant project.

**Status:** Early development (0.1.0). This repository is not the full private assistant, a cloud service, or an autonomous publishing agent.

## What it does

- Draft structured plans with one to eight distinct steps.
- Store drafts locally in SQLite; create real tasks only after explicit approval of the exact revision.
- Keep workspaces logically isolated, and maintain a minimal event log.
- Enforce dependencies and prevent duplicate approval of the same draft.
- Run offline with the Python standard library. No API keys, model downloads, or paid services are required.

## Quick start

Python 3.10+.

```sh
python -m sylvie_core --workspace teaching draft "Prepare a lesson" "Outline" "Verify"
python -m sylvie_core --workspace teaching drafts
# Copy the plan id and revision from the output and approve only after reviewing it.
python -m sylvie_core --workspace teaching approve PLAN_ID REVISION
python -m sylvie_core --workspace teaching tasks
```

The default database is `~/.sylvie-core/ledger.sqlite`. Use `--db PATH` for a separate database. To test:

```sh
python -m unittest -v
```

## Privacy and limitations

Data stays in the local database. It is **not encrypted**; use OS permissions and full-disk encryption as appropriate. Workspace separation is logical, not a security boundary between untrusted users with access to the same file. This core cannot approve plans by itself, execute commands, publish content, access cloud accounts, or provide real-world identity verification.

## Roadmap

- Document model-adapter interfaces for optional local Ollama inference.
- Expand concurrency and migration tests.
- Add a standalone user interface only after approval and isolation tests.
- Publish a reproducible release and gather real feedback from educators and developers.

Issues and contributions are welcome. Please never submit credentials, private classroom records, or personal data in an issue.

## License

MIT. See [LICENSE](LICENSE).
