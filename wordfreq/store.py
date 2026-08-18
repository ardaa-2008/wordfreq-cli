"""A tiny sqlite3 store so past counting runs can be compared later."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS counts (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    word TEXT NOT NULL,
    hits INTEGER NOT NULL,
    PRIMARY KEY (run_id, word)
);
"""


class RunStore:
    """Wrap one sqlite file holding runs and their word counts."""

    def __init__(self, path):
        self.path = Path(path)
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def close(self):
        self._conn.close()

    def save_run(self, label, ranked):
        """Insert one run plus its (word, hits) pairs and return the run id."""
        if not label:
            raise ValueError("label must not be empty")
        with self._conn:
            cursor = self._conn.execute("INSERT INTO runs (label) VALUES (?)", (label,))
            run_id = int(cursor.lastrowid)
            self._conn.executemany(
                "INSERT INTO counts (run_id, word, hits) VALUES (?, ?, ?)",
                [(run_id, word, hits) for word, hits in ranked],
            )
        return run_id

    def load_run(self, run_id):
        """Read a stored run back in ranked order."""
        rows = self._conn.execute(
            "SELECT word, hits FROM counts WHERE run_id = ? ORDER BY hits DESC, word ASC",
            (run_id,),
        ).fetchall()
        return [(row["word"], row["hits"]) for row in rows]

    def list_runs(self):
        """Summarise every stored run with its word count."""
        rows = self._conn.execute(
            "SELECT r.id, r.label, r.created_at, COUNT(c.word) AS words "
            "FROM runs AS r LEFT JOIN counts AS c ON c.run_id = r.id "
            "GROUP BY r.id ORDER BY r.id"
        ).fetchall()
        return [dict(row) for row in rows]

    def latest_run_id(self):
        row = self._conn.execute("SELECT MAX(id) AS id FROM runs").fetchone()
        return row["id"]

    def drop_run(self, run_id):
        """Delete one run; its counts go with it through the cascade."""
        with self._conn:
            cursor = self._conn.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        return cursor.rowcount
