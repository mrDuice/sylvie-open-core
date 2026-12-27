"""An extracted, hardened local planning pattern from Sylvie Nova.

All mutations are explicit calls. No automatic chat retention, shell execution,
cloud synchronization, or external posting.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager
import hashlib
import json
import os
import re
import sqlite3
import uuid

SCHEMA = """
CREATE TABLE IF NOT EXISTS drafts (
  id TEXT PRIMARY KEY, workspace TEXT NOT NULL, title TEXT NOT NULL,
  steps TEXT NOT NULL, revision TEXT NOT NULL, created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
  id INTEGER PRIMARY KEY, workspace TEXT NOT NULL, project TEXT NOT NULL,
  title TEXT NOT NULL, predecessor INTEGER, done INTEGER NOT NULL DEFAULT 0,
  FOREIGN KEY(predecessor) REFERENCES tasks(id)
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY, workspace TEXT NOT NULL, action TEXT NOT NULL,
  reference TEXT NOT NULL, created TEXT NOT NULL
);
"""

def validate_workspace(workspace: str) -> str:
    if not isinstance(workspace, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", workspace):
        raise ValueError("Workspace must contain 1–64 letters, digits, underscores or hyphens.")
    return workspace

def validate_steps(steps: list[str]) -> list[str]:
    if not isinstance(steps, list) or not 1 <= len(steps) <= 8:
        raise ValueError("Provide one to eight plain-text steps.")
    result = []
    for step in steps:
        if not isinstance(step, str) or any(c in step for c in "\r\n|") or step.strip().startswith("/"):
            raise ValueError("Each step must be a single plain-text title.")
        step = " ".join(step.split())
        if not 1 <= len(step) <= 160:
            raise ValueError("Each step must contain 1–160 characters.")
        result.append(step)
    if len({s.casefold() for s in result}) != len(result):
        raise ValueError("Duplicate steps are not allowed.")
    return result

def _stamp() -> str:
    return datetime.now(timezone.utc).isoformat()

def _revision(workspace: str, title: str, steps: list[str]) -> str:
    payload = json.dumps([workspace, title, steps], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()

@dataclass(frozen=True)
class Plan:
    id: str
    workspace: str
    title: str
    steps: tuple[str, ...]
    revision: str

class Ledger:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not self.path.exists():
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        with self._connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _event(db, workspace, action, reference):
        db.execute("INSERT INTO events(workspace, action, reference, created) VALUES(?,?,?,?)",
                   (workspace, action, reference, _stamp()))

    def draft(self, workspace: str, title: str, steps: list[str]) -> Plan:
        workspace = validate_workspace(workspace)
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 160 or "\n" in title:
            raise ValueError("Provide a short project title.")
        title = title.strip()
        steps = validate_steps(steps)
        plan = Plan(uuid.uuid4().hex, workspace, title, tuple(steps), _revision(workspace, title, steps))
        with self._connect() as db:
            db.execute("INSERT INTO drafts VALUES(?,?,?,?,?,?)",
                       (plan.id, workspace, title, json.dumps(steps, ensure_ascii=False), plan.revision, _stamp()))
            self._event(db, workspace, "drafted", plan.id)
        return plan

    def drafts(self, workspace: str) -> list[Plan]:
        workspace = validate_workspace(workspace)
        with self._connect() as db:
            return [Plan(r["id"], r["workspace"], r["title"], tuple(json.loads(r["steps"])), r["revision"])
                    for r in db.execute("SELECT * FROM drafts WHERE workspace=? ORDER BY created", (workspace,))]

    def approve(self, workspace: str, plan_id: str, revision: str) -> list[int]:
        workspace = validate_workspace(workspace)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM drafts WHERE id=? AND workspace=?", (plan_id, workspace)).fetchone()
            if row is None or row["revision"] != revision:
                raise ValueError("Draft not found, already processed, or revision mismatch.")
            steps = validate_steps(json.loads(row["steps"]))
            if _revision(workspace, row["title"], steps) != revision:
                raise ValueError("Draft integrity check failed.")
            ids = []
            for step in steps:
                task = db.execute("INSERT INTO tasks(workspace,project,title,predecessor) VALUES(?,?,?,?)",
                                  (workspace, row["title"], step, ids[-1] if ids else None)).lastrowid
                ids.append(task)
            db.execute("DELETE FROM drafts WHERE id=? AND workspace=?", (plan_id, workspace))
            self._event(db, workspace, "approved", plan_id)
            return ids

    def tasks(self, workspace: str) -> list[dict]:
        workspace = validate_workspace(workspace)
        with self._connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM tasks WHERE workspace=? ORDER BY id", (workspace,))]

    def complete(self, workspace: str, task_id: int) -> bool:
        workspace = validate_workspace(workspace)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM tasks WHERE workspace=? AND id=?", (workspace, task_id)).fetchone()
            if row is None:
                raise ValueError("Task not found in this workspace.")
            if row["done"]:
                return False
            if row["predecessor"] and not db.execute("SELECT 1 FROM tasks WHERE workspace=? AND id=? AND done=1",
                                                     (workspace, row["predecessor"])).fetchone():
                raise ValueError("Complete the preceding task first.")
            db.execute("UPDATE tasks SET done=1 WHERE workspace=? AND id=?", (workspace, task_id))
            self._event(db, workspace, "completed", str(task_id))
            return True

    def events(self, workspace: str) -> list[dict]:
        workspace = validate_workspace(workspace)
        with self._connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM events WHERE workspace=? ORDER BY id", (workspace,))]


import argparse
from dataclasses import asdict

def main() -> int:
    p = argparse.ArgumentParser(description="Sylvie local work planner")
    p.add_argument("--db", default=str(Path.home() / ".sylvie-core" / "ledger.sqlite"))
    p.add_argument("--workspace", default="personal")
    sub = p.add_subparsers(dest="command", required=True)
    draft = sub.add_parser("draft")
    draft.add_argument("title")
    draft.add_argument("steps", nargs="+")
    sub.add_parser("drafts")
    approve = sub.add_parser("approve")
    approve.add_argument("plan_id")
    approve.add_argument("revision")
    sub.add_parser("tasks")
    done = sub.add_parser("complete")
    done.add_argument("task_id", type=int)
    sub.add_parser("events")
    args = p.parse_args()
    try:
        ledger = Ledger(args.db)
        w = args.workspace
        if args.command == "draft":
            value = asdict(ledger.draft(w, args.title, args.steps))
        elif args.command == "drafts":
            value = [asdict(x) for x in ledger.drafts(w)]
        elif args.command == "approve":
            value = {"created_tasks": ledger.approve(w, args.plan_id, args.revision)}
        elif args.command == "tasks":
            value = ledger.tasks(w)
        elif args.command == "complete":
            value = {"changed": ledger.complete(w, args.task_id)}
        else:
            value = ledger.events(w)
        print(json.dumps(value, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as e:
        p.exit(2, f"Error: {e}\n")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
