"""SQLite migration and serialized atomic writes for local single-instance ownership."""

import json
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any


class Store:
    def __init__(self, path: str = "uedtp.sqlite3") -> None:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.connection.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self.connection.executescript("""
        PRAGMA foreign_keys=ON;
        PRAGMA journal_mode=WAL;
        PRAGMA busy_timeout=5000;
        CREATE TABLE IF NOT EXISTS migrations(version INTEGER PRIMARY KEY);
        INSERT OR IGNORE INTO migrations VALUES(1);
        CREATE TABLE IF NOT EXISTS records(kind TEXT NOT NULL,id TEXT NOT NULL,twin_id TEXT,
          seq INTEGER PRIMARY KEY AUTOINCREMENT,data TEXT NOT NULL,UNIQUE(kind,id));
        CREATE INDEX IF NOT EXISTS records_twin ON records(kind,twin_id,seq);
        CREATE TABLE IF NOT EXISTS batches(twin_id TEXT,key TEXT,digest TEXT,result TEXT,
          PRIMARY KEY(twin_id,key));
        CREATE TRIGGER IF NOT EXISTS immutable_event_update BEFORE UPDATE ON records
          WHEN OLD.kind='event' BEGIN SELECT RAISE(ABORT,'events are append-only'); END;
        CREATE TRIGGER IF NOT EXISTS immutable_event_delete BEFORE DELETE ON records
          WHEN OLD.kind='event' BEGIN SELECT RAISE(ABORT,'events are append-only'); END;
        """)

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self.lock:
            self.connection.execute("BEGIN IMMEDIATE")
            try:
                yield
                self.connection.execute("COMMIT")
            except BaseException:
                self.connection.execute("ROLLBACK")
                raise

    def put(self, kind: str, value: dict[str, Any], twin_id: str | None = None) -> None:
        self.connection.execute(
            "INSERT INTO records(kind,id,twin_id,data) VALUES(?,?,?,?)",
            (kind, value["id"], twin_id, json.dumps(value, allow_nan=False)),
        )

    def count(self, kind: str, twin_id: str | None = None) -> int:
        with self.lock:
            row = self.connection.execute(
                "SELECT COUNT(*) FROM records WHERE kind=? AND (? IS NULL OR twin_id=?)",
                (kind, twin_id, twin_id),
            ).fetchone()
            return int(row[0])

    def get(self, kind: str, identifier: str) -> dict[str, Any]:
        with self.lock:
            row = self.connection.execute(
                "SELECT data FROM records WHERE kind=? AND id=?", (kind, identifier)
            ).fetchone()
        if row is None:
            raise KeyError(f"{kind} not found")
        return json.loads(row[0])  # type: ignore[no-any-return]

    def list(self, kind: str, twin_id: str | None = None) -> list[dict[str, Any]]:
        with self.lock:
            rows = self.connection.execute(
                "SELECT data FROM records WHERE kind=? AND (? IS NULL OR twin_id=?) ORDER BY seq",
                (kind, twin_id, twin_id),
            ).fetchall()
            return [json.loads(row[0]) for row in rows]
