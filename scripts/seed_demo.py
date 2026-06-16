"""
seed_demo.py

Populates the database with demo progress so that, on first launch, the
application looks like the design screenshots (A–H mastered, I/J in progress,
streak 7, average ~92%).
Idempotent: deletes and re-inserts the rows for the demo user.

Run from sign_language_app/:
    python scripts/seed_demo.py
"""

import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import config  # noqa: E402
from storage import (  # noqa: E402
    LetterProgress, Storage, STATUS_IN_PROGRESS, STATUS_MASTERED,
)

USER = "Lucas Kovač"

MASTERED = {
    "A": 0.94, "B": 0.93, "C": 0.95, "D": 0.91,
    "E": 0.96, "F": 0.92, "G": 0.93, "H": 0.90,
}
IN_PROGRESS = {"I": (0.86, 1), "J": (0.71, 1)}


def main() -> None:
    db = Storage(config.DB_PATH)
    user = db.get_or_create_user(USER)
    conn = db._conn  # the demo script is allowed to touch low-level internals

    conn.execute("DELETE FROM letter_progress WHERE user_id = ?", (user.id,))
    conn.execute("DELETE FROM activity WHERE user_id = ?", (user.id,))
    conn.execute("DELETE FROM sessions WHERE user_id = ?", (user.id,))
    conn.commit()

    today = date.today().isoformat()

    for letter, acc in MASTERED.items():
        db.upsert_letter_progress(user.id, LetterProgress(
            letter=letter, status=STATUS_MASTERED, clean_reps=3,
            total_reps=4, best_accuracy=acc, last_practiced_at=today,
        ))
    for letter, (acc, reps) in IN_PROGRESS.items():
        db.upsert_letter_progress(user.id, LetterProgress(
            letter=letter, status=STATUS_IN_PROGRESS, clean_reps=reps,
            total_reps=reps + 1, best_accuracy=acc, last_practiced_at=today,
        ))

    # Streak
    db.update_streak(user.id, current=7, longest=21, active_date=today)

    # Recent activity (feed) — newest first by id
    feed = [
        ("F", STATUS_MASTERED, 0.92),
        ("E", STATUS_MASTERED, 0.96),
        ("D", "rep", 0.88),
        ("D", STATUS_MASTERED, 0.91),
        ("C", STATUS_MASTERED, 0.95),
    ]
    for letter, kind, acc in feed:
        db.add_activity(user.id, letter, kind, acc)

    # Reps today = 12 (for "Reps today")
    extra = 12 - len(feed)
    for _ in range(max(extra, 0)):
        db.add_activity(user.id, "H", "rep", 0.88)

    # Sessions for average accuracy (~92% over the last 7)
    for i, avg in enumerate([0.90, 0.91, 0.92, 0.93, 0.92, 0.94, 0.91]):
        started = (datetime.now() - timedelta(days=i, minutes=30)).isoformat()
        ended = (datetime.now() - timedelta(days=i)).isoformat()
        cur = conn.execute(
            "INSERT INTO sessions (user_id, started_at, ended_at, avg_accuracy, reps) "
            "VALUES (?, ?, ?, ?, ?)",
            (user.id, started, ended, avg, 12),
        )
        _ = cur
    conn.commit()
    db.close()

    print("Seed done: 8 mastered, 2 in progress, streak 7, ~92% average.")


if __name__ == "__main__":
    main()
