"""Portable SQLite episodic memory with append-only hashed revisions."""

import json
import sqlite3
from pathlib import Path
from uuid import UUID

from macroswing.market.history import canonical, digest
from macroswing.patterns.research import safe_path


class DecisionStore:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS revisions (case_id TEXT, revision INTEGER, payload TEXT NOT NULL, hash TEXT NOT NULL, previous_hash TEXT NOT NULL, PRIMARY KEY(case_id,revision))"
            )

    def connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def save(self, case):
        identifier = str(UUID(case["analysis_id"]))
        payload = canonical(case).decode("utf-8")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute(
                "SELECT revision,hash FROM revisions WHERE case_id=? ORDER BY revision DESC LIMIT 1",
                (identifier,),
            ).fetchone()
            revision, previous = (prior[0] + 1, prior[1]) if prior else (1, "")
            hashed = digest(canonical({"previous": previous, "payload": case}))
            db.execute(
                "INSERT INTO revisions VALUES(?,?,?,?,?)",
                (identifier, revision, payload, hashed, previous),
            )
        return hashed

    def get(self, case_id):
        identifier = str(UUID(case_id))
        with self.connect() as db:
            rows = db.execute(
                "SELECT payload,hash,previous_hash FROM revisions WHERE case_id=? ORDER BY revision",
                (identifier,),
            ).fetchall()
        if not rows:
            raise KeyError("analysis not found")
        previous = ""
        for payload, hashed, parent in rows:
            value = json.loads(payload)
            if (
                parent != previous
                or digest(canonical({"previous": parent, "payload": value})) != hashed
            ):
                raise ValueError("decision-memory integrity failure")
            previous = hashed
        return value

    def list_cases(self):
        with self.connect() as db:
            rows = db.execute(
                "SELECT r.payload FROM revisions r JOIN (SELECT case_id,MAX(revision) revision FROM revisions GROUP BY case_id) x ON r.case_id=x.case_id AND r.revision=x.revision ORDER BY r.rowid DESC"
            ).fetchall()
        return [
            {
                k: c.get(k)
                for k in ("analysis_id", "question", "state", "status", "action", "review")
            }
            for (payload,) in rows
            for c in [json.loads(payload)]
        ]

    def replay(self, case_id, root):
        case = self.get(case_id)
        refs = {}
        for call in case["tool_calls"]:
            for ref in call.get("result", {}).get("artifacts", []):
                refs[ref["path"]] = ref["sha256"]
        for path, expected in refs.items():
            if digest(safe_path(root, path).read_bytes()) != expected:
                raise ValueError("replay artifact changed: " + path)
        return {
            "mode": "EXACT_RECORDED_REPLAY_NO_INFERENCE",
            "verified_artifacts": len(refs),
            "case": case,
        }
