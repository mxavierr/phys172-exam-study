"""SQLite persistence. One file: phys172_ref/drill/data/progress.sqlite3 (override with PHYS172_DB)."""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

from . import saved_payloads

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "progress.sqlite3"

SCHEMA = """
CREATE TABLE IF NOT EXISTS questions (
  id TEXT PRIMARY KEY,
  archetype TEXT NOT NULL,
  topic TEXT NOT NULL,
  seed INTEGER NOT NULL,
  payload TEXT NOT NULL,       -- JSON sent to the client (no answer)
  private TEXT NOT NULL,       -- JSON kept server-side: worked line, mistake tags, answer
  correct INTEGER NOT NULL,    -- index of the correct option after shuffle
  variant TEXT NOT NULL DEFAULT 'standard',
  lever INTEGER NOT NULL DEFAULT 0,
  mode TEXT NOT NULL,          -- drill | mock
  is_review INTEGER NOT NULL DEFAULT 0,
  created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  question_id TEXT NOT NULL,
  archetype TEXT NOT NULL,
  topic TEXT NOT NULL,
  variant TEXT NOT NULL DEFAULT 'standard',
  lever INTEGER NOT NULL DEFAULT 0,
  choice INTEGER,              -- NULL = unanswered (mock)
  correct INTEGER NOT NULL,
  ms INTEGER,
  mode TEXT NOT NULL,
  qnum INTEGER NOT NULL,       -- drill question counter at answer time
  created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS mastery (
  archetype TEXT PRIMARY KEY,
  topic TEXT NOT NULL,
  rating REAL NOT NULL,
  n INTEGER NOT NULL DEFAULT 0,
  n_correct INTEGER NOT NULL DEFAULT 0,
  streak INTEGER NOT NULL DEFAULT 0,
  best_streak INTEGER NOT NULL DEFAULT 0,
  last_q INTEGER,
  updated_at REAL
);
CREATE TABLE IF NOT EXISTS review (
  archetype TEXT PRIMARY KEY,
  stage INTEGER NOT NULL,      -- index into review schedule
  miss_q INTEGER NOT NULL,     -- question counter at the miss
  miss_at REAL NOT NULL,       -- unix time of the miss
  due_q INTEGER,
  due_at REAL
);
CREATE TABLE IF NOT EXISTS state (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS warmup_log (   -- warm-up game answers (app/warmup.py): readiness is recomputed from these
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  question_id TEXT NOT NULL UNIQUE,
  archetype TEXT NOT NULL,
  topic TEXT NOT NULL,
  tier INTEGER NOT NULL,       -- 1 technique drill, 2 basic exam-style item
  correct INTEGER NOT NULL,
  ms INTEGER,
  target_s INTEGER NOT NULL,   -- target at answer time, multiplier included
  ratio REAL NOT NULL,         -- time / target
  credit REAL NOT NULL,        -- readiness credit (timing zone; 0 when wrong)
  exact INTEGER NOT NULL DEFAULT 0,  -- an exact reshow of a missed problem
  created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS mock_exams (
  id TEXT PRIMARY KEY,
  started_at REAL NOT NULL,
  submitted_at REAL,
  duration_s INTEGER NOT NULL,
  payload TEXT NOT NULL,       -- JSON: question ids, flags, answers, mix notes
  score REAL
);
"""

TABLES = ["questions", "attempts", "mastery", "review", "state", "mock_exams", "warmup_log"]


def db_path() -> Path:
    return Path(os.environ.get("PHYS172_DB", DEFAULT_PATH))


def connect(path: Path | None = None, *, journal_mode: str = "WAL") -> sqlite3.Connection:
    p = path or db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p, check_same_thread=False, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute(f"PRAGMA journal_mode={journal_mode}")
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript(SCHEMA)
    return con


@contextmanager
def transaction(con: sqlite3.Connection):
    """Join the caller's transaction, or commit or roll back the entire operation."""
    if con.in_transaction:
        yield
        return
    con.execute("BEGIN IMMEDIATE")
    try:
        yield
        con.commit()
    except BaseException:
        con.rollback()
        raise


def get_state(con: sqlite3.Connection, key: str, default=None):
    row = con.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
    return json.loads(row["value"]) if row else default


def set_state(con: sqlite3.Connection, key: str, value) -> None:
    con.execute(
        "INSERT INTO state(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, json.dumps(value)),
    )


def export_all(con: sqlite3.Connection) -> dict:
    out = {"format": "phys172-drill-progress", "version": 1, "tables": {}}
    for t in TABLES:
        out["tables"][t] = [dict(r) for r in con.execute(f"SELECT * FROM {t}")]
    return out


def import_all(con: sqlite3.Connection, data: dict) -> dict:
    if data.get("format") != "phys172-drill-progress":
        raise ValueError("not a PHYS 172 drill progress file")
    tables = data.get("tables")
    if data.get("version") != 1 or not isinstance(tables, dict) or set(tables) != set(TABLES):
        raise ValueError("incomplete or unsupported progress backup")
    for rows in tables.values():
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("invalid progress table")
    question_ids = {row.get("id") for row in tables["questions"]}
    if any(row.get("question_id") not in question_ids for row in tables["attempts"] + tables["warmup_log"]):
        raise ValueError("progress backup references missing questions")
    for row in tables["questions"]:
        try:
            saved_payloads.question(row["payload"])
        except (TypeError, KeyError, IndexError, AttributeError) as e:
            raise ValueError("invalid saved question") from e
    for row in tables["mock_exams"]:
        try:
            if not set(saved_payloads.mock(row["payload"])["qids"]) <= question_ids:
                raise ValueError("progress backup references missing mock questions")
        except (TypeError, KeyError) as e:
            raise ValueError("invalid mock progress") from e
    counts = {}
    try:
        with transaction(con):
            for t in TABLES:
                con.execute(f"DELETE FROM {t}")
                rows = tables.get(t, [])
                cols = {r[1] for r in con.execute(f"PRAGMA table_info({t})")}
                for r in rows:
                    keys = [k for k in r if k in cols]
                    con.execute(
                        f"INSERT INTO {t} ({','.join(keys)}) VALUES ({','.join('?' * len(keys))})",
                        [r[k] for k in keys],
                    )
                counts[t] = len(rows)
    except (sqlite3.Error, TypeError) as e:
        raise ValueError("invalid progress rows") from e
    return counts
