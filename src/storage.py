"""
storage.py

Low-level SQLite layer: schema + CRUD. No business logic (mastery, streak
computation go into progress.py). The UI / ProgressService hold a single
Storage instance.

Tables:
    users           — user + streak counters
    letter_progress — per-letter progress (status, clean reps, best accuracy)
    sessions        — practice sessions (for "avg accuracy last N sessions")
    activity        — event feed ("Recent activity")
"""

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import config

# Letter status
STATUS_NOT_STARTED = "not_started"
STATUS_IN_PROGRESS = "in_progress"
STATUS_MASTERED = "mastered"


# ----------------------------------------------------------------------
# Models (readable rows from the database)
# ----------------------------------------------------------------------

@dataclass
class User:
    id: int
    name: str
    created_at: str
    current_streak: int
    longest_streak: int
    last_active_date: str | None


@dataclass
class LetterProgress:
    letter: str
    status: str
    clean_reps: int
    total_reps: int
    best_accuracy: float
    last_practiced_at: str | None


@dataclass
class ActivityEvent:
    id: int
    letter: str
    event_type: str          # "rep" | "in_progress" | "mastered"
    accuracy: float
    created_at: str


@dataclass
class Session:
    id: int
    started_at: str
    ended_at: str | None
    avg_accuracy: float
    reps: int


_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT NOT NULL UNIQUE,
    created_at       TEXT NOT NULL,
    current_streak   INTEGER NOT NULL DEFAULT 0,
    longest_streak   INTEGER NOT NULL DEFAULT 0,
    last_active_date TEXT
);

CREATE TABLE IF NOT EXISTS letter_progress (
    user_id           INTEGER NOT NULL,
    letter            TEXT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'not_started',
    clean_reps        INTEGER NOT NULL DEFAULT 0,
    total_reps        INTEGER NOT NULL DEFAULT 0,
    best_accuracy     REAL NOT NULL DEFAULT 0.0,
    last_practiced_at TEXT,
    PRIMARY KEY (user_id, letter),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL,
    started_at   TEXT NOT NULL,
    ended_at     TEXT,
    avg_accuracy REAL NOT NULL DEFAULT 0.0,
    reps         INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS activity (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    letter     TEXT NOT NULL,
    event_type TEXT NOT NULL,
    accuracy   REAL NOT NULL DEFAULT 0.0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
"""


class Storage:
    """Thin wrapper around the SQLite connection with CRUD methods."""

    def __init__(self, db_path: Path | str = config.DB_PATH):
        db_path = Path(db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------

    def get_or_create_user(self, name: str) -> User:
        row = self._conn.execute(
            "SELECT * FROM users WHERE name = ?", (name,)
        ).fetchone()
        if row is None:
            self._conn.execute(
                "INSERT INTO users (name, created_at) VALUES (?, ?)",
                (name, datetime.now().isoformat()),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM users WHERE name = ?", (name,)
            ).fetchone()
        return self._row_to_user(row)

    def update_streak(self, user_id: int, current: int, longest: int, active_date: str) -> None:
        self._conn.execute(
            "UPDATE users SET current_streak = ?, longest_streak = ?, last_active_date = ? "
            "WHERE id = ?",
            (current, longest, active_date, user_id),
        )
        self._conn.commit()

    def get_user_by_id(self, user_id: int) -> User | None:
        row = self._conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._row_to_user(row) if row else None

    # ------------------------------------------------------------------
    # Per-letter progress
    # ------------------------------------------------------------------

    def get_letter_progress(self, user_id: int, letter: str) -> LetterProgress | None:
        row = self._conn.execute(
            "SELECT * FROM letter_progress WHERE user_id = ? AND letter = ?",
            (user_id, letter),
        ).fetchone()
        return self._row_to_progress(row) if row else None

    def get_all_letter_progress(self, user_id: int) -> dict[str, LetterProgress]:
        rows = self._conn.execute(
            "SELECT * FROM letter_progress WHERE user_id = ?", (user_id,)
        ).fetchall()
        return {r["letter"]: self._row_to_progress(r) for r in rows}

    def reset_letter_progress(self, user_id: int, letter: str) -> None:
        """Deletes the progress for a single letter (resets it to 'not started')."""
        self._conn.execute(
            "DELETE FROM letter_progress WHERE user_id = ? AND letter = ?",
            (user_id, letter),
        )
        self._conn.commit()

    def upsert_letter_progress(self, user_id: int, p: LetterProgress) -> None:
        self._conn.execute(
            """
            INSERT INTO letter_progress
                (user_id, letter, status, clean_reps, total_reps, best_accuracy, last_practiced_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, letter) DO UPDATE SET
                status = excluded.status,
                clean_reps = excluded.clean_reps,
                total_reps = excluded.total_reps,
                best_accuracy = excluded.best_accuracy,
                last_practiced_at = excluded.last_practiced_at
            """,
            (user_id, p.letter, p.status, p.clean_reps, p.total_reps,
             p.best_accuracy, p.last_practiced_at),
        )
        self._conn.commit()

    # ------------------------------------------------------------------
    # Activity (feed)
    # ------------------------------------------------------------------

    def add_activity(self, user_id: int, letter: str, event_type: str, accuracy: float) -> None:
        self._conn.execute(
            "INSERT INTO activity (user_id, letter, event_type, accuracy, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, letter, event_type, accuracy, datetime.now().isoformat()),
        )
        self._conn.commit()

    def get_recent_activity(self, user_id: int, limit: int) -> list[ActivityEvent]:
        rows = self._conn.execute(
            "SELECT * FROM activity WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [
            ActivityEvent(r["id"], r["letter"], r["event_type"], r["accuracy"], r["created_at"])
            for r in rows
        ]

    def count_reps_on(self, user_id: int, day: str) -> int:
        """Number of rep events on the given date (YYYY-MM-DD)."""
        row = self._conn.execute(
            "SELECT COUNT(*) AS n FROM activity WHERE user_id = ? AND date(created_at) = ?",
            (user_id, day),
        ).fetchone()
        return row["n"]

    # ------------------------------------------------------------------
    # Sessions
    # ------------------------------------------------------------------

    def create_session(self, user_id: int) -> int:
        cur = self._conn.execute(
            "INSERT INTO sessions (user_id, started_at) VALUES (?, ?)",
            (user_id, datetime.now().isoformat()),
        )
        self._conn.commit()
        return cur.lastrowid

    def end_session(self, session_id: int, avg_accuracy: float, reps: int) -> None:
        self._conn.execute(
            "UPDATE sessions SET ended_at = ?, avg_accuracy = ?, reps = ? WHERE id = ?",
            (datetime.now().isoformat(), avg_accuracy, reps, session_id),
        )
        self._conn.commit()

    def get_recent_sessions(self, user_id: int, limit: int) -> list[Session]:
        rows = self._conn.execute(
            "SELECT * FROM sessions WHERE user_id = ? AND ended_at IS NOT NULL "
            "ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [
            Session(r["id"], r["started_at"], r["ended_at"], r["avg_accuracy"], r["reps"])
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def close(self) -> None:
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            id=row["id"], name=row["name"], created_at=row["created_at"],
            current_streak=row["current_streak"], longest_streak=row["longest_streak"],
            last_active_date=row["last_active_date"],
        )

    @staticmethod
    def _row_to_progress(row: sqlite3.Row) -> LetterProgress:
        return LetterProgress(
            letter=row["letter"], status=row["status"], clean_reps=row["clean_reps"],
            total_reps=row["total_reps"], best_accuracy=row["best_accuracy"],
            last_practiced_at=row["last_practiced_at"],
        )
