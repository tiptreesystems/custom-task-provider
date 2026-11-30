"""Per-user notes, kept in a SQLite file."""

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL
)
"""


class Note(BaseModel):
    id: int
    text: str
    # ISO 8601 text, so results stay JSON when tasx sends them to Althea.
    created_at: str


class NoteStore:
    """Holds only the file path; every operation opens its own connection."""

    def __init__(self, database_path: Path):
        self.database_path = database_path

    def add(self, user_id: str, text: str) -> Note:
        created_at = datetime.now(timezone.utc).isoformat()
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                "INSERT INTO notes (user_id, text, created_at) VALUES (?, ?, ?)",
                (user_id, text, created_at),
            )
        return Note(id=cursor.lastrowid, text=text, created_at=created_at)

    def search(self, user_id: str, query: str, limit: int | None = None) -> list[Note]:
        """The user's notes containing `query`, ignoring case, newest first."""
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT id, text, created_at FROM notes"
                " WHERE user_id = ? AND instr(casefold(text), casefold(?)) > 0"
                " ORDER BY id DESC LIMIT ?",
                (user_id, query, -1 if limit is None else limit),
            ).fetchall()
        return [Note(id=row[0], text=row[1], created_at=row[2]) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path)
        # SQLite's lower() folds only A-Z; this makes "ÉCOLE" match "école" too.
        connection.create_function("casefold", 1, str.casefold, deterministic=True)
        connection.execute(SCHEMA)
        return connection
